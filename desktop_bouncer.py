"""
Desktop Bouncer - A bouncing icon overlay that bounces off desktop icons
Compatible with Windows 10+
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import win32gui
import win32con
import win32api
import ctypes
import os
import sys
import random
import json
from PIL import Image, ImageTk, ImageDraw
import math


class DesktopIcon:
    """Represents a desktop icon with its position and size"""
    def __init__(self, x, y, width, height, name=""):
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.name = name
        self.rect = (x, y, x + width, y + height)
    
    def __repr__(self):
        return f"Icon({self.name}, {self.x}, {self.y}, {self.width}x{self.height})"

class DesktopBouncer:
    def __init__(self, root):
        self.root = root
        self.root.title("Desktop Bouncer")
        
        # Window setup - transparent overlay, NOT on top
        self.root.attributes('-transparentcolor', 'black')
        self.root.attributes('-topmost', False)
        self.root.overrideredirect(True)
        
        # Store shortcut path for icon manipulation (may not exist)
        try:
            desktop = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop')
            self.shortcut_path = os.path.join(desktop, "Desktop Bouncer.lnk")
            if not os.path.exists(self.shortcut_path):
                self.shortcut_path = None
                print("Desktop shortcut not found - icon manipulation disabled")
        except Exception as e:
            print(f"Could not locate desktop shortcut: {e}")
            self.shortcut_path = None
        
        # Get screen dimensions
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        
        # Set window to fullscreen
        self.root.geometry(f"{self.screen_width}x{self.screen_height}+0+0")
        
        # Create canvas
        self.canvas = tk.Canvas(
            self.root,
            width=self.screen_width,
            height=self.screen_height,
            bg='black',
            highlightthickness=0
        )
        self.canvas.pack()
        
        # Bouncing object properties - temporary values, will be updated after finding shortcut
        self.x = 100  # Temporary value
        self.y = 100  # Temporary value
        self.dx = random.choice([-3, -2, 2, 3])
        self.dy = random.choice([-3, -2, 2, 3])
        self.logo_size = 56
        self.speed_multiplier = 1.0
        
        # Color tinting - start with white (no tint) so it looks like original
        self.colors = [
            (255, 255, 255), # White (no tint - original image)
            (255, 0, 0),     # Red
            (255, 165, 0),   # Orange
            (255, 255, 0),   # Yellow
            (0, 255, 0),     # Green
            (0, 255, 255),   # Cyan
            (0, 0, 255),     # Blue
            (128, 0, 255),   # Purple
            (255, 0, 255),   # Magenta
        ]
        self.current_color_index = 0
        self.enable_color_change = True  # Toggle for color changes
        
        # Desktop icons list
        self.desktop_icons = []
        self.icon_detection_interval = 5000
        
        # Debug mode
        self.debug_mode = False
        self.debug_rectangles = []
        
        # Load default image
        self.image = None
        self.photo = None
        self.canvas_image = None
        
        # Get the correct path for config file
        # Always use current working directory for user config (not bundled resources)
        self.config_file = os.path.join(os.getcwd(), "bouncer_config.json")
        
        # GIF animation support
        self.is_gif = False
        self.gif_frames = []
        self.gif_frames_original = []  # Store original frames for resizing
        self.current_frame = 0
        self.frame_durations = []
        self.frame_counter = 0
        self.gif_speed_multiplier = 1.0
        self.resize_timer = None  # For debouncing size changes
        
        # Sound support
        self.sound_enabled = True
        self.bounce_sounds = []  # List of sounds for random playback
        try:
            import pygame
            pygame.mixer.init()
            self.has_pygame = True
        except:
            self.has_pygame = False
            print("pygame not available - sound disabled")
        
        # Trail effect
        self.trail_length = 0  # Number of trail images to show
        self.trail_positions = []  # List of (x, y, image) tuples
        
        self.load_saved_image()  # Load saved image or create default
        
        # Hide shortcut icon IMMEDIATELY before anything else appears
        # Don't update it yet - we'll do that on exit with the final image
        if self.shortcut_path:
            try:
                self.hide_shortcut_icon()
            except Exception as e:
                print(f"Could not hide shortcut icon: {e}")
                # Continue anyway - not critical
        
        # Control panel - always visible
        self.controls_visible = True
        self.dragging = False
        self.drag_start_x = 0
        self.drag_start_y = 0
        self.create_control_panel()
        
        # First, gather icon data (but don't build collision list yet)
        self.gather_desktop_icon_data()
        
        # Use mouse-based detection to find shortcut position
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        
        point = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
        mouse_x_at_start = point.x
        mouse_y_at_start = point.y
        
        # Convert mouse to raw coordinates for comparison with icon positions
        mouse_raw_x = mouse_x_at_start + self.x_offset
        mouse_raw_y = mouse_y_at_start
        
        # Find icon closest to mouse position (this is the shortcut)
        self.shortcut_icon_index = None
        closest_icon = None
        closest_distance = float('inf')
        
        if hasattr(self, 'all_icons_data'):
            for i, x, y, name in self.all_icons_data:
                # Check distance to raw position
                distance = math.sqrt((x - mouse_raw_x)**2 + (y - mouse_raw_y)**2)
                if distance < closest_distance:
                    closest_distance = distance
                    closest_icon = (i, x, y)
        
        if closest_icon and closest_distance < 500:  # Within 500 pixels
            i, x, y = closest_icon
            self.shortcut_icon_index = i  # Remember which icon is the shortcut
            # Apply offset correction
            self.x = x - self.x_offset
            self.y = y
            print(f"Starting from shortcut icon (index {i}) at position ({self.x}, {self.y})")
        else:
            # Fallback to center of screen if no icon found near mouse
            self.x = self.screen_width // 2
            self.y = self.screen_height // 2
        
        # NOW build the collision list (skipping the shortcut)
        self.build_collision_list()
        
        # Mouse tracking
        self.mouse_x = 0
        self.mouse_y = 0
        self.mouse_collision_radius = 20
        
        # Bind quit key
        self.root.bind('<Escape>', self.quit_app)
        
        # Start animation
        self.animate()
        
        # Schedule periodic icon detection
        self.root.after(self.icon_detection_interval, self.periodic_icon_detection)
        
        # Start mouse position polling
        self.poll_mouse_position()
    
    def poll_mouse_position(self):
        """Poll mouse position continuously using Windows API"""
        try:
            class POINT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
            
            point = POINT()
            ctypes.windll.user32.GetCursorPos(ctypes.byref(point))
            self.mouse_x = point.x
            self.mouse_y = point.y
        except Exception as e:
            print(f"Error getting mouse position: {e}")
        
        self.root.after(16, self.poll_mouse_position)
    
    def load_saved_image(self):
        """Load saved image from config or create default"""
        # Try to load saved configuration
        saved_image_path = None
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    saved_image_path = config.get('image_path')
                    print(f"Found saved config: {saved_image_path}")
            except Exception as e:
                print(f"Could not load config: {e}")
        
        # Try to load the saved image
        if saved_image_path and os.path.exists(saved_image_path):
            try:
                self.load_image_file(saved_image_path)
                print(f"Loaded saved image: {saved_image_path}")
                self.update_canvas_image()
                return
            except Exception as e:
                print(f"Could not load saved image: {e}")
        
        # Fall back to default DVD logo
        self.create_default_image()
    
    def load_image_file(self, filepath):
        """Load image file (supports GIF animation)"""
        img = Image.open(filepath)
        
        # Check if it's an animated GIF
        try:
            img.seek(1)  # Try to seek to second frame
            self.is_gif = True
            print(f"Detected animated GIF!")
            
            # Load all frames
            self.gif_frames = []
            self.gif_frames_original = []  # Reset for new GIF
            self.frame_durations = []
            img.seek(0)
            
            try:
                while True:
                    frame = img.copy().convert('RGBA')
                    # Store original for resizing
                    self.gif_frames_original.append(frame.copy())
                    # Store resized for display
                    frame_resized = frame.resize((self.logo_size, self.logo_size), Image.LANCZOS)
                    self.gif_frames.append(frame_resized)
                    
                    # Get frame duration (in milliseconds)
                    duration = img.info.get('duration', 100)
                    self.frame_durations.append(duration)
                    
                    img.seek(img.tell() + 1)
            except EOFError:
                pass  # End of frames
            
            print(f"Loaded {len(self.gif_frames)} frames")
            self.image = self.gif_frames[0]
            self.current_frame = 0
            self.frame_counter = 0
            # Store original first frame for icon saving
            self.original_image = self.gif_frames[0].copy()
            
        except EOFError:
            # Not animated or only one frame
            self.is_gif = False
            img.seek(0)
            img = img.convert('RGBA')
            img = img.resize((self.logo_size, self.logo_size), Image.LANCZOS)
            self.image = img
            # Store original for icon saving
            self.original_image = img.copy()
    
    def create_default_image(self):
        """Create a default DVD-style logo"""
        img = Image.new('RGBA', (self.logo_size, self.logo_size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        draw.ellipse([5, 5, self.logo_size-5, self.logo_size-5], 
                     fill=self.colors[self.current_color_index] + (255,),
                     outline=(255, 255, 255, 255),
                     width=3)
        
        try:
            from PIL import ImageFont
            font = ImageFont.truetype("arial.ttf", 20)
            text = "DVD"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            text_x = (self.logo_size - text_width) // 2
            text_y = (self.logo_size - text_height) // 2
            draw.text((text_x, text_y), text, fill=(255, 255, 255, 255), font=font)
        except:
            draw.text((15, 20), "DVD", fill=(255, 255, 255, 255))
        
        self.image = img
        self.original_image = img.copy()  # Store original for icon saving
        self.update_canvas_image()
    
    def save_config(self, image_path):
        """Save configuration to file"""
        try:
            config = {'image_path': image_path}
            with open(self.config_file, 'w') as f:
                json.dump(config, f)
            print(f"Saved config: {image_path}")
        except Exception as e:
            print(f"Could not save config: {e}")
    
    def apply_color_tint(self, img, color):
        """Apply color tint to image with reduced strength to minimize transparency artifacts"""
        img = img.copy()
        pixels = img.load()
        
        # Blend factor: 0.5 means 50% original color, 50% tint color
        # This reduces artifacts while still showing color changes
        blend = 0.6
        
        for i in range(img.size[0]):
            for j in range(img.size[1]):
                r, g, b, a = pixels[i, j]
                if a > 0:
                    # Blend between original and tinted color
                    tinted_r = int(r * color[0] / 255)
                    tinted_g = int(g * color[1] / 255)
                    tinted_b = int(b * color[2] / 255)
                    
                    r = int(r * blend + tinted_r * (1 - blend))
                    g = int(g * blend + tinted_g * (1 - blend))
                    b = int(b * blend + tinted_b * (1 - blend))
                    pixels[i, j] = (r, g, b, a)
        
        return img
    
    def update_canvas_image(self):
        """Update the image on canvas with current color"""
        tinted_img = self.apply_color_tint(self.image, self.colors[self.current_color_index])
        self.photo = ImageTk.PhotoImage(tinted_img)
        
        if self.canvas_image:
            self.canvas.delete(self.canvas_image)
        
        self.canvas_image = self.canvas.create_image(
            self.x, self.y, image=self.photo, anchor=tk.CENTER
        )
    
    def change_color(self, event=None):
        """Change to next color"""
        self.current_color_index = (self.current_color_index + 1) % len(self.colors)
        self.update_canvas_image()
    
    def gather_desktop_icon_data(self):
        """Gather desktop icon data without building collision list yet"""
        self.all_icons_data = []
        self.x_offset = 0
        
        try:
            import struct
            import win32process
            
            progman = win32gui.FindWindow("Progman", None)
            
            def enum_windows_callback(hwnd, results):
                if win32gui.GetClassName(hwnd) == "WorkerW":
                    shelldll = win32gui.FindWindowEx(hwnd, 0, "SHELLDLL_DefView", None)
                    if shelldll:
                        results.append(shelldll)
                return True
            
            results = []
            win32gui.EnumWindows(enum_windows_callback, results)
            
            if not results:
                shelldll = win32gui.FindWindowEx(progman, 0, "SHELLDLL_DefView", None)
            else:
                shelldll = results[0]
            
            if shelldll:
                listview = win32gui.FindWindowEx(shelldll, 0, "SysListView32", None)
                
                if listview:
                    _, pid = win32process.GetWindowThreadProcessId(listview)
                    
                    PROCESS_VM_OPERATION = 0x0008
                    PROCESS_VM_READ = 0x0010
                    PROCESS_VM_WRITE = 0x0020
                    process_handle = ctypes.windll.kernel32.OpenProcess(
                        PROCESS_VM_OPERATION | PROCESS_VM_READ | PROCESS_VM_WRITE,
                        False,
                        pid
                    )
                    
                    if process_handle:
                        buffer_size = 4096
                        remote_buffer = ctypes.windll.kernel32.VirtualAllocEx(
                            process_handle,
                            None,
                            buffer_size,
                            0x1000 | 0x2000,
                            0x04
                        )
                        
                        if remote_buffer:
                            LVM_GETITEMCOUNT = 0x1004
                            item_count = win32api.SendMessage(listview, LVM_GETITEMCOUNT, 0, 0)
                            
                            LVM_GETITEMPOSITION = 0x1010
                            LVM_GETITEMTEXT = 0x102D
                            icon_width = 75
                            icon_height = 90
                            
                            # First pass: collect positions and names
                            icons_data = []
                            for i in range(min(item_count, 50)):
                                try:
                                    # Get position
                                    local_buffer = struct.pack('ll', 0, 0)
                                    written = ctypes.c_ulong(0)
                                    ctypes.windll.kernel32.WriteProcessMemory(
                                        process_handle,
                                        remote_buffer,
                                        local_buffer,
                                        len(local_buffer),
                                        ctypes.byref(written)
                                    )
                                    
                                    win32api.SendMessage(listview, LVM_GETITEMPOSITION, i, remote_buffer)
                                    
                                    read_buffer = ctypes.create_string_buffer(8)
                                    read = ctypes.c_ulong(0)
                                    ctypes.windll.kernel32.ReadProcessMemory(
                                        process_handle,
                                        remote_buffer,
                                        read_buffer,
                                        8,
                                        ctypes.byref(read)
                                    )
                                    
                                    x, y = struct.unpack('ll', read_buffer.raw[:8])
                                    
                                    # Get icon name/text
                                    text_buffer = ctypes.create_string_buffer(260)
                                    text_remote = ctypes.windll.kernel32.VirtualAllocEx(
                                        process_handle,
                                        None,
                                        260,
                                        0x1000 | 0x2000,
                                        0x04
                                    )
                                    
                                    if text_remote:
                                        # Create LVITEM structure
                                        lvitem = struct.pack('iiPiiPii', 0, i, text_remote, 259, 0, 0, 0, 0)
                                        lvitem_remote = ctypes.windll.kernel32.VirtualAllocEx(
                                            process_handle,
                                            None,
                                            len(lvitem),
                                            0x1000 | 0x2000,
                                            0x04
                                        )
                                        
                                        if lvitem_remote:
                                            written = ctypes.c_ulong(0)
                                            ctypes.windll.kernel32.WriteProcessMemory(
                                                process_handle,
                                                lvitem_remote,
                                                lvitem,
                                                len(lvitem),
                                                ctypes.byref(written)
                                            )
                                            
                                            win32api.SendMessage(listview, LVM_GETITEMTEXT, i, lvitem_remote)
                                            
                                            read = ctypes.c_ulong(0)
                                            ctypes.windll.kernel32.ReadProcessMemory(
                                                process_handle,
                                                text_remote,
                                                text_buffer,
                                                260,
                                                ctypes.byref(read)
                                            )
                                            
                                            icon_name = text_buffer.value.decode('utf-16-le', errors='ignore').strip('\x00')
                                            
                                            if x >= 0 and y >= 0:
                                                icons_data.append((i, x, y, icon_name))
                                            
                                            ctypes.windll.kernel32.VirtualFreeEx(process_handle, lvitem_remote, 0, 0x8000)
                                        
                                        ctypes.windll.kernel32.VirtualFreeEx(process_handle, text_remote, 0, 0x8000)
                                
                                except Exception as e:
                                    continue
                            
                            # Calculate offset based on minimum X across all icons
                            if icons_data:
                                min_x = min(icon[1] for icon in icons_data)
                                
                                # Improved offset: assume leftmost icon should be at x=10
                                if min_x > 100:
                                    self.x_offset = min_x - 10
                                    print(f"Detected X offset: {self.x_offset} based on min_x={min_x} (monitor width: {self.screen_width})")
                                else:
                                    self.x_offset = 0
                                    print(f"No X offset needed (min_x={min_x})")
                            else:
                                self.x_offset = 0
                            
                            # Store all icons data for later
                            self.all_icons_data = icons_data
                            self.icon_width = icon_width
                            self.icon_height = icon_height
                            
                            ctypes.windll.kernel32.VirtualFreeEx(
                                process_handle,
                                remote_buffer,
                                0,
                                0x8000
                            )
                        
                        ctypes.windll.kernel32.CloseHandle(process_handle)
        
        except Exception as e:
            print(f"Error detecting desktop icons: {e}")
            self.create_default_icon_positions()
    
    def build_collision_list(self):
        """Build collision list from gathered icon data, excluding the shortcut"""
        self.desktop_icons = []
        
        if hasattr(self, 'all_icons_data') and self.all_icons_data:
            # Add all icons EXCEPT the shortcut
            for i, x, y, name in self.all_icons_data:
                # Skip the shortcut icon (no collision with it)
                if hasattr(self, 'shortcut_icon_index') and i == self.shortcut_icon_index:
                    print(f"Skipping icon {i} (this is the shortcut) - no collision")
                    continue
                
                adjusted_x = x - self.x_offset
                adjusted_y = y
                
                if adjusted_x < self.screen_width and adjusted_y < self.screen_height:
                    self.desktop_icons.append(
                        DesktopIcon(adjusted_x, adjusted_y, self.icon_width, self.icon_height, name if name else f"Icon_{i}")
                    )
            
            print(f"Built collision list with {len(self.desktop_icons)} icons")
        else:
            print("No icon data available, using default layout")
            self.create_default_icon_positions()
    
    def create_default_icon_positions(self):
        """Create default icon grid"""
        icon_width = 75
        icon_height = 90
        spacing_x = 90
        spacing_y = 100
        
        max_cols = 3
        max_rows = (self.screen_height - 100) // spacing_y
        
        for col in range(max_cols):
            for row in range(int(max_rows)):
                icon_x = 10 + (col * spacing_x)
                icon_y = 10 + (row * spacing_y)
                
                if icon_y < self.screen_height - 100:
                    self.desktop_icons.append(
                        DesktopIcon(icon_x, icon_y, icon_width, icon_height, f"Grid_{col}_{row}")
                    )
        
        print(f"Created {len(self.desktop_icons)} default icon positions")
    
    def periodic_icon_detection(self):
        """Periodically update desktop icon positions"""
        self.gather_desktop_icon_data()
        self.build_collision_list()
        self.root.after(self.icon_detection_interval, self.periodic_icon_detection)
    
    def draw_debug_boxes(self):
        """Draw debug rectangles showing icon collision boxes"""
        for rect_id in self.debug_rectangles:
            self.canvas.delete(rect_id)
        self.debug_rectangles = []
        
        if not self.debug_mode:
            return
        
        # Draw bouncer collision box (in red)
        bouncer_left = self.x - self.logo_size // 2
        bouncer_right = self.x + self.logo_size // 2
        bouncer_top = self.y - self.logo_size // 2
        bouncer_bottom = self.y + self.logo_size // 2
        
        bouncer_rect = self.canvas.create_rectangle(
            bouncer_left, bouncer_top,
            bouncer_right, bouncer_bottom,
            outline='#FF0000', width=3
        )
        self.debug_rectangles.append(bouncer_rect)
        
        bouncer_label = self.canvas.create_text(
            self.x, self.y + self.logo_size // 2 + 15,
            text=f"Bouncer\n({int(self.x)}, {int(self.y)})",
            fill='#FF0000',
            font=('Arial', 8, 'bold')
        )
        self.debug_rectangles.append(bouncer_label)
        
        # Draw icon collision boxes (in green)
        for icon in self.desktop_icons:
            rect_id = self.canvas.create_rectangle(
                icon.x, icon.y,
                icon.x + icon.width, icon.y + icon.height,
                outline='#00FF00', width=2
            )
            self.debug_rectangles.append(rect_id)
            
            label_id = self.canvas.create_text(
                icon.x + icon.width // 2,
                icon.y + icon.height // 2,
                text=f"{icon.name}\n{icon.x},{icon.y}",
                fill='#00FF00',
                font=('Arial', 7)
            )
            self.debug_rectangles.append(label_id)
    
    def toggle_debug(self):
        """Toggle debug visualization mode"""
        self.debug_mode = not self.debug_mode
        if not self.debug_mode:
            for rect_id in self.debug_rectangles:
                self.canvas.delete(rect_id)
            self.debug_rectangles = []
    
    def hide_console(self):
        """Hide the console window"""
        try:
            import win32gui
            import win32con
            console = ctypes.windll.kernel32.GetConsoleWindow()
            if console:
                ctypes.windll.user32.ShowWindow(console, 0)  # SW_HIDE = 0
        except Exception as e:
            print(f"Could not hide console: {e}")
    
    def show_console(self):
        """Show the console window"""
        try:
            import win32gui
            import win32con
            console = ctypes.windll.kernel32.GetConsoleWindow()
            if console:
                ctypes.windll.user32.ShowWindow(console, 5)  # SW_SHOW = 5
        except Exception as e:
            print(f"Could not show console: {e}")
    
    def toggle_console(self):
        """Toggle console window visibility"""
        if self.console_var.get():
            self.show_console()
        else:
            self.hide_console()
    
    def toggle_color_change(self):
        """Toggle color change on bounce"""
        self.enable_color_change = self.color_var.get()
        if not self.enable_color_change:
            # Reset to white (no tint)
            self.current_color_index = 0
            self.update_canvas_image()
    
    def toggle_sound(self):
        """Toggle sound on/off"""
        self.sound_enabled = self.sound_var.get()
    
    def toggle_control_panel(self):
        """Minimize/restore the control panel"""
        if self.controls_visible:
            # Minimize - show only title bar
            self.control_frame.place(x=20, y=self.screen_height - 40, width=320, height=35)
            self.controls_visible = False
        else:
            # Restore full panel
            self.control_frame.place(x=20, y=self.screen_height - 420, width=320, height=400)
            self.controls_visible = True
    
    def play_bounce_sound(self):
        """Play random bounce sound if enabled and available"""
        if self.sound_enabled and self.has_pygame and self.bounce_sounds:
            try:
                # Randomly select a sound from the list
                sound = random.choice(self.bounce_sounds)
                sound.play()
            except Exception as e:
                print(f"Error playing sound: {e}")
    
    def load_bounce_sound(self):
        """Load custom bounce sounds (can load multiple)"""
        if not self.has_pygame:
            messagebox.showerror("Error", "pygame is not installed!\nInstall it with: pip install pygame")
            return
        
        filenames = filedialog.askopenfilenames(
            title="Select sound file(s) - can select multiple",
            filetypes=[("Sound files", "*.wav *.mp3 *.ogg"), ("All files", "*.*")]
        )
        
        if filenames:
            loaded_count = 0
            try:
                import pygame
                for filename in filenames:
                    try:
                        sound = pygame.mixer.Sound(filename)
                        self.bounce_sounds.append(sound)
                        loaded_count += 1
                        print(f"Loaded: {filename}")
                    except Exception as e:
                        print(f"Failed to load {filename}: {e}")
                
                if loaded_count > 0:
                    messagebox.showinfo("Success", f"Loaded {loaded_count} sound(s)!\nTotal sounds: {len(self.bounce_sounds)}\nRandom sound will play on each bounce.")
                else:
                    messagebox.showerror("Error", "Failed to load any sounds!")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load sounds: {e}")
    
    def check_collision_with_mouse(self):
        """Check if bouncer collides with mouse cursor"""
        distance = math.sqrt((self.x - self.mouse_x)**2 + (self.y - self.mouse_y)**2)
        
        if distance < (self.logo_size // 2 + self.mouse_collision_radius):
            angle = math.atan2(self.y - self.mouse_y, self.x - self.mouse_x)
            speed = math.sqrt(self.dx**2 + self.dy**2)
            self.dx = math.cos(angle) * speed
            self.dy = math.sin(angle) * speed
            if self.enable_color_change:
                self.current_color_index = (self.current_color_index + 1) % len(self.colors)
            self.play_bounce_sound()
            self.x += self.dx * 3
            self.y += self.dy * 3
            return True
        
        return False
    
    def check_collision_with_icons(self):
        """Check if bouncer collides with any desktop icons"""
        bouncer_left = self.x - self.logo_size // 2
        bouncer_right = self.x + self.logo_size // 2
        bouncer_top = self.y - self.logo_size // 2
        bouncer_bottom = self.y + self.logo_size // 2
        
        for icon in self.desktop_icons:
            if (bouncer_right > icon.x and bouncer_left < icon.x + icon.width and
                bouncer_bottom > icon.y and bouncer_top < icon.y + icon.height):
                
                overlap_left = bouncer_right - icon.x
                overlap_right = (icon.x + icon.width) - bouncer_left
                overlap_top = bouncer_bottom - icon.y
                overlap_bottom = (icon.y + icon.height) - bouncer_top
                
                min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
                
                if min_overlap == overlap_left or min_overlap == overlap_right:
                    self.dx = -self.dx
                else:
                    self.dy = -self.dy
                
                if self.enable_color_change:
                    self.current_color_index = (self.current_color_index + 1) % len(self.colors)
                self.play_bounce_sound()
                return True
        
        return False
    
    def animate(self):
        """Animate the bouncing logo"""
        # Handle GIF frame animation
        if self.is_gif and self.gif_frames:
            self.frame_counter += 16  # 16ms per frame
            # Apply GIF speed multiplier (lower speed = slower animation)
            current_duration = self.frame_durations[self.current_frame] / self.gif_speed_var.get()
            
            if self.frame_counter >= current_duration:
                self.frame_counter = 0
                self.current_frame = (self.current_frame + 1) % len(self.gif_frames)
                self.image = self.gif_frames[self.current_frame]
        
        self.x += self.dx * self.speed_multiplier
        self.y += self.dy * self.speed_multiplier
        
        mouse_collision = self.check_collision_with_mouse()
        
        if not mouse_collision and self.check_collision_with_icons():
            self.x += self.dx * 2
            self.y += self.dy * 2
        
        # Only change color on actual collision/bounce if enabled
        if self.x - self.logo_size // 2 <= 0 or self.x + self.logo_size // 2 >= self.screen_width:
            self.dx = -self.dx
            if self.enable_color_change:
                self.current_color_index = (self.current_color_index + 1) % len(self.colors)
            self.play_bounce_sound()
        
        if self.y - self.logo_size // 2 <= 0 or self.y + self.logo_size // 2 >= self.screen_height:
            self.dy = -self.dy
            if self.enable_color_change:
                self.current_color_index = (self.current_color_index + 1) % len(self.colors)
            self.play_bounce_sound()
        
        self.x = max(self.logo_size // 2, min(self.x, self.screen_width - self.logo_size // 2))
        self.y = max(self.logo_size // 2, min(self.y, self.screen_height - self.logo_size // 2))
        
        # Update trail - trail_length directly controls max trail frames
        if self.trail_length > 0:
            # Add current position to trail
            tinted_img = self.apply_color_tint(self.image, self.colors[self.current_color_index])
            self.trail_positions.append((self.x, self.y, tinted_img.copy()))
            
            # Keep trail at specified length (trail_length = max frames)
            if len(self.trail_positions) > self.trail_length:
                self.trail_positions.pop(0)
            
            # Draw trail with fading opacity
            for i, (tx, ty, trail_img) in enumerate(self.trail_positions[:-1]):
                # Calculate age of this trail position (0 = oldest, len-2 = newest)
                age = len(self.trail_positions) - i - 2
                
                # Calculate opacity based on age relative to max trail length
                opacity_factor = ((age + 1) / self.trail_length) ** 2
                opacity_factor = min(1.0, opacity_factor)  # Cap at 1.0
                
                # Apply opacity by modifying the alpha channel
                trail_with_alpha = trail_img.copy().convert('RGBA')
                
                # Get the alpha channel and multiply it by opacity factor
                alpha = trail_with_alpha.split()[3]
                alpha = alpha.point(lambda p: int(p * opacity_factor))
                trail_with_alpha.putalpha(alpha)
                
                trail_photo = ImageTk.PhotoImage(trail_with_alpha)
                self.canvas.create_image(tx, ty, image=trail_photo, anchor=tk.CENTER)
                # Store reference to prevent garbage collection
                if not hasattr(self, 'trail_photos'):
                    self.trail_photos = []
                self.trail_photos.append(trail_photo)
                if len(self.trail_photos) > 50:  # Limit stored photos
                    self.trail_photos.pop(0)
        else:
            # If trail_length is 0, clear any existing trail
            self.trail_positions = []
        
        self.update_canvas_image()
        
        if self.debug_mode:
            self.draw_debug_boxes()
        
        self.root.after(16, self.animate)
    
    def create_control_panel(self):
        """Create the control panel for settings"""
        self.control_frame = tk.Frame(self.root, bg='#2b2b2b', relief=tk.RAISED, bd=2)
        self.control_frame.place(x=20, y=self.screen_height - 420, width=320, height=500)
        
        # Title bar with minimize button (draggable)
        title_frame = tk.Frame(self.control_frame, bg='#2b2b2b', cursor='fleur')
        title_frame.pack(fill=tk.X, pady=5)
        
        title = tk.Label(title_frame, text="Desktop Bouncer Controls", 
                        bg='#2b2b2b', fg='white', font=('Arial', 12, 'bold'), cursor='fleur')
        title.pack(side=tk.LEFT, padx=10)
        
        # Bind drag events to title and title_frame
        title_frame.bind('<Button-1>', self.start_drag)
        title_frame.bind('<B1-Motion>', self.on_drag)
        title_frame.bind('<ButtonRelease-1>', self.stop_drag)
        title.bind('<Button-1>', self.start_drag)
        title.bind('<B1-Motion>', self.on_drag)
        title.bind('<ButtonRelease-1>', self.stop_drag)
        
        minimize_btn = tk.Button(title_frame, text="−", command=self.toggle_control_panel,
                                bg='#444444', fg='white', relief=tk.FLAT, 
                                font=('Arial', 14, 'bold'), width=2)
        minimize_btn.pack(side=tk.RIGHT, padx=5)
        
        size_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        size_frame.pack(pady=5)
        tk.Label(size_frame, text="Logo Size:", bg='#2b2b2b', fg='white').pack(side=tk.LEFT)
        self.size_var = tk.IntVar(value=self.logo_size)
        size_scale = tk.Scale(size_frame, from_=32, to=128, orient=tk.HORIZONTAL,
                             variable=self.size_var, bg='#2b2b2b', fg='white',
                             highlightthickness=0, length=150, command=self.on_size_change)
        size_scale.pack(side=tk.LEFT, padx=5)
        
        speed_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        speed_frame.pack(pady=5)
        tk.Label(speed_frame, text="Speed:", bg='#2b2b2b', fg='white').pack(side=tk.LEFT)
        self.speed_var = tk.DoubleVar(value=self.speed_multiplier)
        speed_scale = tk.Scale(speed_frame, from_=0.5, to=10.0, resolution=0.1,
                              orient=tk.HORIZONTAL, variable=self.speed_var,
                              bg='#2b2b2b', fg='white', highlightthickness=0, length=150,
                              command=self.on_speed_change)
        speed_scale.pack(side=tk.LEFT, padx=5)
        
        # Trail length control
        trail_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        trail_frame.pack(pady=5)
        tk.Label(trail_frame, text="Trail Length:", bg='#2b2b2b', fg='white').pack(side=tk.LEFT)
        self.trail_var = tk.IntVar(value=self.trail_length)
        trail_scale = tk.Scale(trail_frame, from_=0, to=20, orient=tk.HORIZONTAL,
                              variable=self.trail_var, bg='#2b2b2b', fg='white',
                              highlightthickness=0, length=150, command=self.on_trail_change)
        trail_scale.pack(side=tk.LEFT, padx=5)
        
        # GIF speed control (only visible when GIF is loaded)
        self.gif_speed_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        if self.is_gif:
            self.gif_speed_frame.pack(pady=5)
        tk.Label(self.gif_speed_frame, text="GIF Speed:", bg='#2b2b2b', fg='white').pack(side=tk.LEFT)
        self.gif_speed_var = tk.DoubleVar(value=self.gif_speed_multiplier)
        self.gif_speed_scale = tk.Scale(self.gif_speed_frame, from_=0.1, to=3.0, resolution=0.1,
                              orient=tk.HORIZONTAL, variable=self.gif_speed_var,
                              bg='#2b2b2b', fg='white', highlightthickness=0, length=150)
        self.gif_speed_scale.pack(side=tk.LEFT, padx=5)
        
        self.debug_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        self.debug_frame.pack(pady=5)
        self.debug_var = tk.BooleanVar(value=False)
        debug_check = tk.Checkbutton(self.debug_frame, text="Show Collision Boxes", 
                                     variable=self.debug_var, command=self.toggle_debug,
                                     bg='#2b2b2b', fg='white', selectcolor='#444444',
                                     activebackground='#2b2b2b', activeforeground='white')
        debug_check.pack()
        
        color_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        color_frame.pack(pady=5)
        self.color_var = tk.BooleanVar(value=True)
        color_check = tk.Checkbutton(color_frame, text="Color Change on Bounce", 
                                     variable=self.color_var, command=self.toggle_color_change,
                                     bg='#2b2b2b', fg='white', selectcolor='#444444',
                                     activebackground='#2b2b2b', activeforeground='white')
        color_check.pack()
        
        sound_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        sound_frame.pack(pady=5)
        self.sound_var = tk.BooleanVar(value=True)
        sound_check = tk.Checkbutton(sound_frame, text="Enable Bounce Sound", 
                                     variable=self.sound_var, command=self.toggle_sound,
                                     bg='#2b2b2b', fg='white', selectcolor='#444444',
                                     activebackground='#2b2b2b', activeforeground='white')
        sound_check.pack()
        
        # Hide console by default
        self.hide_console()
        
        btn_frame = tk.Frame(self.control_frame, bg='#2b2b2b')
        btn_frame.pack(pady=5)
        
        load_img_btn = tk.Button(btn_frame, text="Load Image", command=self.load_custom_image,
                                bg='#2196F3', fg='white', relief=tk.FLAT, padx=10)
        load_img_btn.pack(side=tk.LEFT, padx=5)
        
        load_sound_btn = tk.Button(btn_frame, text="Load Sound", command=self.load_bounce_sound,
                                   bg='#FF9800', fg='white', relief=tk.FLAT, padx=10)
        load_sound_btn.pack(side=tk.LEFT, padx=5)
        
        exit_btn = tk.Button(btn_frame, text="Exit", command=self.quit_app,
                            bg='#F44336', fg='white', relief=tk.FLAT, padx=10)
        exit_btn.pack(side=tk.RIGHT, padx=5)
        
        info_text = "ESC: quit | Mouse over to interact"
        info_label = tk.Label(self.control_frame, text=info_text, bg='#2b2b2b', 
                            fg='#aaaaaa', font=('Arial', 8))
        info_label.pack(pady=5)
    
    def on_size_change(self, event=None):
        """Handle size slider change with debouncing"""
        # Cancel previous timer if exists
        if self.resize_timer:
            self.root.after_cancel(self.resize_timer)
        
        # Schedule resize after 300ms delay
        self.resize_timer = self.root.after(300, self.apply_size_change)
    
    def apply_size_change(self):
        """Apply size change (called after debounce delay)"""
        new_size = self.size_var.get()
        if new_size != self.logo_size:
            self.logo_size = new_size
            
            # Resize GIF frames if it's a GIF
            if self.is_gif and self.gif_frames_original:
                self.gif_frames = []
                for orig_frame in self.gif_frames_original:
                    resized = orig_frame.resize((self.logo_size, self.logo_size), Image.LANCZOS)
                    self.gif_frames.append(resized)
                self.image = self.gif_frames[self.current_frame]
            elif self.image:
                # For non-GIF, just resize the current image
                # Store original if not already stored
                if not hasattr(self, 'original_image'):
                    self.original_image = self.image.copy()
                self.image = self.original_image.resize((self.logo_size, self.logo_size), Image.LANCZOS)
            
            self.update_canvas_image()
    
    def on_speed_change(self, event=None):
        """Handle speed slider change"""
        self.speed_multiplier = self.speed_var.get()
    
    def start_drag(self, event):
        """Start dragging the control panel"""
        self.dragging = True
        self.drag_start_x = event.x
        self.drag_start_y = event.y
    
    def on_drag(self, event):
        """Handle dragging the control panel"""
        if self.dragging:
            # Get current panel position
            panel_info = self.control_frame.place_info()
            current_x = int(panel_info.get('x', 0))
            current_y = int(panel_info.get('y', 0))
            
            # Calculate new position
            new_x = current_x + event.x - self.drag_start_x
            new_y = current_y + event.y - self.drag_start_y
            
            # Keep panel within screen bounds
            panel_width = int(panel_info.get('width', 320))
            panel_height = int(panel_info.get('height', 400))
            
            new_x = max(0, min(new_x, self.screen_width - panel_width))
            new_y = max(0, min(new_y, self.screen_height - panel_height))
            
            # Move the panel
            self.control_frame.place(x=new_x, y=new_y, width=panel_width, height=panel_height)
    
    def stop_drag(self, event):
        """Stop dragging the control panel"""
        self.dragging = False
    
    def on_trail_change(self, event=None):
        """Handle trail length slider change"""
        self.trail_length = self.trail_var.get()
        # Trail will adjust automatically in animate loop
    
    def load_custom_image(self):
        """Load a custom image"""
        filename = filedialog.askopenfilename(
            title="Select an image",
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                self.load_image_file(filename)
                self.update_canvas_image()
                
                # Save the image path to config
                self.save_config(filename)
                
                # Update the bouncer_icon.ico file for next launch
                icon_path = os.path.join(os.getcwd(), "bouncer_icon.ico")
                icon_img = self.image.copy()
                icon_img = icon_img.resize((64, 64), Image.LANCZOS)
                icon_img.save(icon_path, format='ICO', sizes=[(64, 64)])
                
                # Show/hide GIF speed control based on whether it's a GIF
                if self.is_gif:
                    self.gif_speed_frame.pack(pady=5, before=self.debug_frame)
                else:
                    self.gif_speed_frame.pack_forget()
                
                gif_msg = " (GIF animation detected!)" if self.is_gif else ""
                # messagebox.showinfo("Success", f"Image loaded and saved!{gif_msg}\nThis image will be used next time you launch the bouncer.\nShortcut icon will update when you exit.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load image: {e}")
    
    def update_shortcut_icon(self, img, log_file=None):
        """Update the desktop shortcut icon with the current image"""
        def log(msg):
            if log_file:
                log_file.write(f"  {msg}\n")
            print(msg)
        
        try:
            # Save the current image as an icon
            icon_path = os.path.join(os.getcwd(), "bouncer_icon.ico")
            
            # Delete old icon file first to ensure clean write
            if os.path.exists(icon_path):
                os.remove(icon_path)
                log(f"Removed old icon file: {icon_path}")
            else:
                log(f"No existing icon file found")
            
            # Create a copy at icon size (use original untinted image)
            icon_img = img.copy()
            icon_img = icon_img.resize((64, 64), Image.LANCZOS)
            icon_img.save(icon_path, format='ICO', sizes=[(64, 64)])
            log(f"Created new icon file: {icon_path}")
            
            # Verify file exists
            if os.path.exists(icon_path):
                size = os.path.getsize(icon_path)
                log(f"Icon file verified, size: {size} bytes")
            else:
                log(f"ERROR: Icon file was not created!")
            
            # Update the shortcut if it exists
            desktop = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop')
            shortcut_path = os.path.join(desktop, "Desktop Bouncer.lnk")
            
            if os.path.exists(shortcut_path):
                from win32com.client import Dispatch
                shell = Dispatch('WScript.Shell')
                shortcut = shell.CreateShortCut(shortcut_path)
                shortcut.IconLocation = icon_path
                shortcut.save()
                log(f"Updated shortcut to use: {icon_path}")
            else:
                log(f"ERROR: Shortcut not found at: {shortcut_path}")
        
        except Exception as e:
            log(f"ERROR in update_shortcut_icon: {e}")
    
    def hide_shortcut_icon(self):
        """Hide the shortcut icon by making it transparent"""
        try:
            # Create a 1x1 fully transparent icon
            transparent_icon_path = os.path.join(os.getcwd(), "transparent_icon.ico")
            transparent_img = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
            transparent_img.save(transparent_icon_path, format='ICO', sizes=[(16, 16)])
            
            # Update shortcut to use transparent icon
            from win32com.client import Dispatch
            shell = Dispatch('WScript.Shell')
            shortcut = shell.CreateShortCut(self.shortcut_path)
            shortcut.IconLocation = transparent_icon_path
            shortcut.save()
            
            print("Hidden shortcut icon")
        except Exception as e:
            print(f"Could not hide shortcut icon: {e}")
    
    def show_shortcut_icon(self):
        """Restore the shortcut icon to the bouncer icon"""
        try:
            if not self.shortcut_path or not os.path.exists(self.shortcut_path):
                return
            
            # Use the current bouncer icon
            icon_path = os.path.join(os.getcwd(), "bouncer_icon.ico")
            
            from win32com.client import Dispatch
            shell = Dispatch('WScript.Shell')
            shortcut = shell.CreateShortCut(self.shortcut_path)
            if os.path.exists(icon_path):
                # Force Windows to refresh by first setting to a different icon, then back
                # This prevents Windows from using a cached icon
                shortcut.IconLocation = r"%windir%\System32\SHELL32.dll,238"
                shortcut.save()
                
                # Small delay to ensure Windows processes the change
                import time
                time.sleep(0.1)
                
                # Now set to the actual icon
                shortcut.IconLocation = icon_path
                shortcut.save()
            else:
                shortcut.IconLocation = r"%windir%\System32\SHELL32.dll,238"
                shortcut.save()
                print("Could not find new shortcut icon, going back to the other")
            
            print("Restored shortcut icon")
        except Exception as e:
            print(f"Could not restore shortcut icon: {e}")
    
    def quit_app(self, event=None):
        """Quit the application"""
        print("Quitting Desktop Bouncer...")
        
        try:
            # Only do icon manipulation if shortcut exists
            if hasattr(self, 'shortcut_path') and self.shortcut_path:
                try:
                    # Update bouncer_icon.ico with ORIGINAL untinted image
                    if hasattr(self, 'original_image') and self.original_image:
                        self.update_shortcut_icon(self.original_image)
                    
                    # Restore shortcut icon before quitting
                    self.show_shortcut_icon()
                    print("Shortcut icon restored")
                except Exception as e:
                    print(f"Could not update shortcut icon: {e}")
                    # Continue anyway - not critical for exit
        except Exception as e:
            print(f"Error during icon cleanup: {e}")
        
        # Always quit, even if icon manipulation fails
        try:
            self.root.quit()
            self.root.destroy()
        except Exception as e:
            print(f"Error during quit: {e}")
            # Force exit if normal quit fails
            import sys
            sys.exit(0)

def check_single_instance():
    """Check if another instance is already running"""
    import tempfile
    import sys
    
    lock_file = os.path.join(tempfile.gettempdir(), 'desktop_bouncer.lock')
    
    if os.path.exists(lock_file):
        # Check if the process is still running
        try:
            with open(lock_file, 'r') as f:
                pid = int(f.read().strip())
            
            # Check if process exists (Windows compatible)
            try:
                import subprocess
                # Use tasklist command on Windows to check if process exists
                result = subprocess.run(['tasklist', '/FI', f'PID eq {pid}'], 
                                      capture_output=True, text=True)
                if str(pid) in result.stdout:
                    print(f"Desktop Bouncer is already running (PID: {pid})")
                    return False
                else:
                    # Process doesn't exist, remove stale lock file
                    print(f"Removing stale lock file for PID {pid}")
                    os.remove(lock_file)
            except Exception as e:
                print(f"Error checking process: {e}, removing lock file")
                os.remove(lock_file)
        except Exception as e:
            print(f"Error reading lock file: {e}")
            # Remove corrupted lock file
            try:
                os.remove(lock_file)
            except:
                pass
    
    # Create lock file with current PID
    try:
        with open(lock_file, 'w') as f:
            f.write(str(os.getpid()))
        print(f"Created lock file with PID {os.getpid()}")
        return True
    except Exception as e:
        print(f"Could not create lock file: {e}")
        return True  # If we can't create lock, just continue

def main():
    """Main entry point"""
    print("Desktop Bouncer - Starting...")
    
    # Check for single instance
    if not check_single_instance():
        print("Desktop Bouncer is already running!")
        try:
            messagebox.showwarning("Already Running", "Desktop Bouncer is already running!")
        except:
            print("Could not show warning dialog")
        return
    
    print("The bouncing icon will bounce off screen edges, desktop icons, and your mouse!")
    print("Press ESC or click Quit to exit.")
    
    try:
        root = tk.Tk()
        app = DesktopBouncer(root)
        root.mainloop()
    except Exception as e:
        import traceback
        print(f"\n!!! ERROR !!!")
        print(f"Exception: {e}")
        print(f"\nFull traceback:")
        traceback.print_exc()
        print("\nPress Enter to exit...")
        input()
    finally:
        # Clean up lock file
        import tempfile
        lock_file = os.path.join(tempfile.gettempdir(), 'desktop_bouncer.lock')
        try:
            if os.path.exists(lock_file):
                os.remove(lock_file)
                print("Removed lock file")
        except:
            pass

if __name__ == "__main__":
    main()

"""
Create a desktop shortcut for Desktop Bouncer with custom icon
"""
import os
import sys
from win32com.client import Dispatch
from PIL import Image, ImageDraw

def create_bouncer_icon():
    """Create an icon file for the shortcut - uses saved image if available"""
    try:
        import json
        
        icon_path = os.path.join(os.getcwd(), "bouncer_icon.ico")
        
        # Always check config first to use the most recent image choice
        config_file = os.path.join(os.getcwd(), "bouncer_config.json")
        saved_image_path = None
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    config = json.load(f)
                    saved_image_path = config.get('image_path')
                    print(f"Found saved config: {saved_image_path}")
            except Exception as e:
                print(f"Could not read config: {e}")
        
        # If we have a saved custom image, recreate the icon from it
        if saved_image_path and os.path.exists(saved_image_path):
            try:
                img = Image.open(saved_image_path)
                img = img.convert('RGBA')
                img = img.resize((64, 64), Image.LANCZOS)
                img.save(icon_path, format='ICO', sizes=[(64, 64)])
                print(f"Created icon from saved image: {saved_image_path}")
                return icon_path
            except Exception as e:
                print(f"Could not use saved image: {e}")
        
        # If icon file already exists and no config, use it
        if os.path.exists(icon_path):
            print(f"Using existing icon: {icon_path}")
            return icon_path
        
        # Fall back to default DVD logo
        logo_size = 64
        img = Image.new('RGBA', (logo_size, logo_size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        
        # Draw circle with red color (initial color)
        draw.ellipse([5, 5, logo_size-5, logo_size-5], 
                     fill=(255, 0, 0, 255),
                     outline=(255, 255, 255, 255),
                     width=3)
        
        # Draw text
        try:
            from PIL import ImageFont
            font = ImageFont.truetype("arial.ttf", 20)
            text = "DVD"
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            text_x = (logo_size - text_width) // 2
            text_y = (logo_size - text_height) // 2
            draw.text((text_x, text_y), text, fill=(255, 255, 255, 255), font=font)
        except:
            draw.text((15, 20), "DVD", fill=(255, 255, 255, 255))
        
        # Save as ICO file
        img.save(icon_path, format='ICO', sizes=[(64, 64)])
        print(f"Created default DVD icon")
        return icon_path
    
    except Exception as e:
        print(f"Warning: Could not create custom icon: {e}")
        return None

def create_desktop_shortcut():
    """Create a shortcut on the desktop with custom icon"""
    try:
        # Get desktop path
        desktop = os.path.join(os.environ['USERPROFILE'], 'Desktop')
        
        # Create shortcut path
        shortcut_path = os.path.join(desktop, "Desktop Bouncer.lnk")
        
        # Get current directory and script path
        current_dir = os.getcwd()
        script_path = os.path.join(current_dir, "desktop_bouncer.py")
        python_path = sys.executable  # Use current Python interpreter
        
        # Create custom icon
        print("Creating custom icon...")
        icon_path = create_bouncer_icon()
        
        # Default starting position (top-left area of desktop)
        shortcut_x, shortcut_y = 50, 50
        
        print("Creating shortcut...")
        # Create shortcut to run bouncer directly (will use mouse-based detection)
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.Targetpath = python_path
        shortcut.Arguments = f'"{script_path}"'
        shortcut.WorkingDirectory = current_dir
        
        # Use custom icon if created, otherwise use default
        if icon_path and os.path.exists(icon_path):
            shortcut.IconLocation = icon_path
            print(f"Using custom icon: {icon_path}")
        else:
            shortcut.IconLocation = r"%windir%\System32\SHELL32.dll,238"
            print("Using default Windows icon")
        
        shortcut.Description = "Bouncing Desktop Icon Screensaver"
        shortcut.save()
        
        print(f"\n✓ SUCCESS! Desktop shortcut created at:")
        print(f"  {shortcut_path}")
        print(f"\nDouble-click 'Desktop Bouncer' on your desktop to launch!")
        print(f"The bouncing icon will start at a random position.")
        
    except Exception as e:
        print(f"\n✗ Error creating shortcut: {e}")
        print("\nIf this continues to fail, you can manually create a shortcut:")
        print(f"1. Right-click on desktop → New → Shortcut")
        print(f"2. Location: {sys.executable} \"{os.path.join(os.getcwd(), 'desktop_bouncer.py')}\"")
        print(f"3. Name it: Desktop Bouncer")

if __name__ == "__main__":
    print("Desktop Bouncer Shortcut Creator")
    print("=" * 40)
    create_desktop_shortcut()
    print("\nDone!")

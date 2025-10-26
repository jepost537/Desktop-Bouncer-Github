"""
Desktop Bouncer Setup Script
Creates desktop shortcut and installs dependencies
"""

import os
import sys
import subprocess
import shutil

def install_dependencies():
    """Install required Python packages"""
    print("Installing dependencies...")
    packages = ['Pillow', 'pywin32', 'pygame']
    
    for package in packages:
        try:
            print(f"Installing {package}...")
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
            print(f"✓ {package} installed successfully")
        except subprocess.CalledProcessError as e:
            print(f"✗ Failed to install {package}: {e}")
            return False
    
    return True

def create_shortcut():
    """Create desktop shortcut"""
    try:
        from win32com.client import Dispatch
        
        desktop = os.path.join(os.environ.get('USERPROFILE', ''), 'Desktop')
        shortcut_path = os.path.join(desktop, "Desktop Bouncer.lnk")
        
        shell = Dispatch('WScript.Shell')
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.TargetPath = sys.executable
        shortcut.Arguments = f'"{os.path.join(os.getcwd(), "desktop_bouncer.py")}"'
        shortcut.WorkingDirectory = os.getcwd()
        shortcut.IconLocation = os.path.join(os.getcwd(), "bouncer_icon.ico")
        shortcut.Description = "Desktop Bouncer - Bouncing Screen Overlay"
        shortcut.save()
        
        print(f"✓ Desktop shortcut created: {shortcut_path}")
        return True
    except Exception as e:
        print(f"✗ Failed to create shortcut: {e}")
        return False

def create_default_icon():
    """Create default icon file if it doesn't exist"""
    icon_path = os.path.join(os.getcwd(), "bouncer_icon.ico")
    
    if not os.path.exists(icon_path):
        try:
            from PIL import Image, ImageDraw
            
            img = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            
            draw.ellipse([5, 5, 59, 59], 
                        fill=(255, 255, 255, 255),
                        outline=(0, 0, 0, 255),
                        width=3)
            
            try:
                from PIL import ImageFont
                font = ImageFont.truetype("arial.ttf", 24)
                draw.text((12, 15), "DVD", fill=(0, 0, 0, 255), font=font)
            except:
                draw.text((12, 20), "DVD", fill=(0, 0, 0, 255))
            
            img.save(icon_path, format='ICO', sizes=[(64, 64)])
            print(f"✓ Default icon created: {icon_path}")
        except Exception as e:
            print(f"✗ Failed to create icon: {e}")

def main():
    """Main setup function"""
    print("=" * 60)
    print("Desktop Bouncer Setup")
    print("=" * 60)
    print()
    
    # Check Python version
    if sys.version_info < (3, 7):
        print("✗ Python 3.7 or higher is required!")
        input("Press Enter to exit...")
        return
    
    print(f"✓ Python {sys.version.split()[0]} detected")
    print()
    
    # Install dependencies
    if not install_dependencies():
        print("\n✗ Setup failed! Could not install dependencies.")
        input("Press Enter to exit...")
        return
    
    print()
    
    # Create default icon
    create_default_icon()
    
    # Create shortcut
    if not create_shortcut():
        print("\n⚠ Warning: Could not create desktop shortcut.")
        print("You can manually run desktop_bouncer.py")
    
    print()
    print("=" * 60)
    print("✓ Setup Complete!")
    print("=" * 60)
    print()
    print("Desktop Bouncer is now installed!")
    print("Double-click the 'Desktop Bouncer' shortcut on your desktop to run.")
    print()
    print("Features:")
    print("  • DVD-style bouncing with customizable image")
    print("  • Animated GIF support")
    print("  • Custom bounce sounds (multiple random sounds)")
    print("  • Trail effect")
    print("  • Collision with desktop icons and mouse")
    print("  • Auto-apply controls")
    print()
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()

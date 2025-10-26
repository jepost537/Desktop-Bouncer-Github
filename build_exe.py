"""
Build Desktop Bouncer as a standalone .exe
Uses PyInstaller to create a single executable file
"""

import subprocess
import sys
import os
import shutil

def install_pyinstaller():
    """Install PyInstaller if not already installed"""
    try:
        import PyInstaller
        print("✓ PyInstaller is already installed")
        return True
    except ImportError:
        print("PyInstaller not found. Installing...")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'pyinstaller'])
            print("✓ PyInstaller installed successfully")
            return True
        except Exception as e:
            print(f"✗ Failed to install PyInstaller: {e}")
            return False

def create_icon():
    """Create icon file if it doesn't exist"""
    icon_path = "bouncer_icon.ico"
    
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
            print(f"✓ Created icon: {icon_path}")
        except Exception as e:
            print(f"⚠ Warning: Could not create icon: {e}")

def build_exe():
    """Build the executable using PyInstaller"""
    print("\n" + "=" * 60)
    print("Building Desktop Bouncer.exe")
    print("=" * 60 + "\n")
    
    # Create icon
    create_icon()
    
    # Check for saved bouncer config and image
    data_files = []
    data_files.append('bouncer_icon.ico;.')
    
    if os.path.exists('bouncer_config.json'):
        print("✓ Found saved bouncer config - will be included in .exe")
        data_files.append('bouncer_config.json;.')
        
        # Read config to find the image
        try:
            import json
            with open('bouncer_config.json', 'r') as f:
                config = json.load(f)
                image_path = config.get('image_path')
                
                if image_path and os.path.exists(image_path):
                    # Get just the filename
                    image_filename = os.path.basename(image_path)
                    # Copy image to current directory if not already there
                    if not os.path.exists(image_filename):
                        shutil.copy2(image_path, image_filename)
                    
                    data_files.append(f'{image_filename};.')
                    print(f"✓ Found saved bouncer image - will be included in .exe: {image_filename}")
                    
                    # Update config to use local filename
                    config['image_path'] = image_filename
                    with open('bouncer_config.json', 'w') as f:
                        json.dump(config, f)
        except Exception as e:
            print(f"⚠ Warning: Could not include saved image: {e}")
    else:
        print("ℹ No saved bouncer found - will use default DVD logo")
    
    # Build add-data argument
    add_data_args = []
    for data in data_files:
        add_data_args.extend(['--add-data', data])
    
    # PyInstaller command
    cmd = [
        'pyinstaller',
        '--name=Desktop Bouncer',
        '--onefile',
        '--windowed',  # No console window
        '--icon=bouncer_icon.ico',
        *add_data_args,  # Include all data files
        '--hidden-import=PIL._tkinter_finder',  # Ensure PIL works
        '--hidden-import=pygame',
        '--hidden-import=win32com.client',
        '--hidden-import=win32gui',
        '--hidden-import=win32api',
        '--hidden-import=win32con',
        '--clean',  # Clean build
        'desktop_bouncer.py'
    ]
    
    print("Running PyInstaller...")
    print(f"Command: {' '.join(cmd)}\n")
    
    try:
        subprocess.check_call(cmd)
        print("\n✓ Build completed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n✗ Build failed: {e}")
        return False

def copy_to_dist():
    """Copy the exe to an easy-to-find location"""
    exe_path = os.path.join('dist', 'Desktop Bouncer.exe')
    
    if os.path.exists(exe_path):
        # Copy to current directory
        shutil.copy2(exe_path, '.')
        size = os.path.getsize(exe_path) / (1024 * 1024)  # MB
        
        print("\n" + "=" * 60)
        print("✓ Executable created successfully!")
        print("=" * 60)
        print(f"\nFile: Desktop Bouncer.exe")
        print(f"Size: {size:.1f} MB")
        print(f"Location: {os.path.abspath('Desktop Bouncer.exe')}")
        print("\nYou can now:")
        print("  1. Double-click 'Desktop Bouncer.exe' to run")
        print("  2. Share this single file with others")
        print("  3. No Python installation needed!")
        print("\nNote: The .exe includes all dependencies.")
        print("First launch may take a few seconds to extract.")
        return True
    else:
        print("\n✗ Executable not found in dist folder")
        return False

def cleanup():
    """Clean up build artifacts"""
    print("\nCleaning up build artifacts...")
    
    dirs_to_remove = ['build', '__pycache__']
    for dirname in dirs_to_remove:
        if os.path.exists(dirname):
            shutil.rmtree(dirname)
            print(f"✓ Removed {dirname}")
    
    # Keep dist folder but mention it
    if os.path.exists('dist'):
        print("✓ Build files kept in 'dist' folder")

def main():
    """Main build process"""
    print("=" * 60)
    print("Desktop Bouncer - EXE Builder")
    print("=" * 60)
    print()
    
    # Check Python version
    if sys.version_info < (3, 7):
        print("✗ Python 3.7 or higher is required!")
        input("Press Enter to exit...")
        return
    
    print(f"✓ Python {sys.version.split()[0]} detected\n")
    
    # Install PyInstaller
    if not install_pyinstaller():
        print("\n✗ Cannot proceed without PyInstaller")
        input("Press Enter to exit...")
        return
    
    # Build the exe
    if build_exe():
        # Copy to accessible location
        if copy_to_dist():
            # Optional cleanup
            print("\nClean up build folders? (recommended)")
            response = input("Clean up? (Y/n): ").strip().lower()
            if response != 'n':
                cleanup()
    
    print()
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()

"""
Create Distribution Package for Desktop Bouncer
Creates a zip file ready to share with others
"""

import os
import shutil
import zipfile
from datetime import datetime

def create_distribution():
    """Package Desktop Bouncer for distribution"""
    
    print("=" * 60)
    print("Desktop Bouncer - Create Distribution Package")
    print("=" * 60)
    print()
    
    # Distribution folder name
    dist_folder = "Desktop-Bouncer"
    zip_filename = f"Desktop-Bouncer-v1.0.zip"
    
    # Files to include
    files_to_include = [
        "desktop_bouncer.py",
        "setup.py",
        "INSTALL.bat",
        "requirements.txt",
        "README.md"
    ]
    
    try:
        # Remove old distribution folder if it exists
        if os.path.exists(dist_folder):
            shutil.rmtree(dist_folder)
            print(f"✓ Removed old {dist_folder} folder")
        
        # Create distribution folder
        os.makedirs(dist_folder)
        print(f"✓ Created {dist_folder} folder")
        
        # Copy files
        for filename in files_to_include:
            if os.path.exists(filename):
                shutil.copy2(filename, dist_folder)
                print(f"✓ Copied {filename}")
            else:
                print(f"⚠ Warning: {filename} not found, skipping...")
        
        print()
        
        # Create zip file
        print(f"Creating {zip_filename}...")
        with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for filename in files_to_include:
                file_path = os.path.join(dist_folder, filename)
                if os.path.exists(file_path):
                    zipf.write(file_path, os.path.join(dist_folder, filename))
        
        print(f"✓ Created {zip_filename}")
        
        # Get file size
        zip_size = os.path.getsize(zip_filename) / 1024  # KB
        
        print()
        print("=" * 60)
        print("✓ Distribution Package Created!")
        print("=" * 60)
        print()
        print(f"Package: {zip_filename}")
        print(f"Size: {zip_size:.1f} KB")
        print()
        print("Contents:")
        for filename in files_to_include:
            if os.path.exists(os.path.join(dist_folder, filename)):
                print(f"  ✓ {filename}")
        print()
        print("This zip file is ready to share!")
        print("Recipients should:")
        print("  1. Extract the zip file")
        print("  2. Double-click INSTALL.bat")
        print("  3. Launch from desktop shortcut")
        print()
        
        # Clean up distribution folder
        shutil.rmtree(dist_folder)
        print(f"✓ Cleaned up temporary {dist_folder} folder")
        
    except Exception as e:
        print(f"✗ Error creating distribution: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = create_distribution()
    print()
    if success:
        print("✓ Success! Distribution package is ready.")
    else:
        print("✗ Failed to create distribution package.")
    print()
    input("Press Enter to exit...")

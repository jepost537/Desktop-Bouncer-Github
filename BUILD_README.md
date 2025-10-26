# Building Desktop Bouncer as a Standalone .exe

This guide explains how to create a standalone `Desktop Bouncer.exe` file that can run without Python installed.

## Quick Start

1. **Double-click** `BUILD_EXE.bat`
2. Wait for build to complete (~1-2 minutes)
3. Find `Desktop Bouncer.exe` in the current folder

That's it! You can now share `Desktop Bouncer.exe` with anyone.

## What You Need

- **Python 3.7+** installed on your computer
- **All dependencies** installed (run `pip install -r requirements.txt`)

## Manual Build

If you prefer to run the build manually:

```bash
python build_exe.py
```

## What Gets Created

After building, you'll have:
- **Desktop Bouncer.exe** - Standalone executable (~20-30 MB)
- **dist/** folder - Contains the exe and build files
- **build/** folder - Temporary build files (can be deleted)

## Build Process

The build script:
1. Installs PyInstaller (if needed)
2. Creates the icon file (if needed)
3. Bundles Desktop Bouncer and all dependencies into a single .exe
4. Copies the .exe to the current folder
5. Cleans up temporary build files (optional)

## Build Options

The .exe is built with these options:
- **--onefile** - Single executable file
- **--windowed** - No console window
- **--icon** - Custom DVD icon
- **Includes all dependencies** - Pillow, pygame, pywin32, etc.

## Sharing the .exe

Once built, you can:
- ✅ Share `Desktop Bouncer.exe` with anyone
- ✅ No Python installation needed
- ✅ No dependencies to install
- ✅ Just double-click to run!

## First Launch

The first time someone runs the .exe:
- It extracts files to a temp folder (~2-3 seconds)
- Then launches normally
- Subsequent launches are instant

## File Size

The .exe file will be approximately:
- **20-30 MB** - Includes Python runtime and all dependencies
- This is normal for PyInstaller executables

## Troubleshooting

### "Build failed" error
- Make sure all dependencies are installed
- Run: `pip install -r requirements.txt`
- Try again

### "PyInstaller not found"
- The script will auto-install it
- If that fails, run: `pip install pyinstaller`

### .exe won't run
- Windows may show "Windows protected your PC"
- Click "More info" → "Run anyway"
- This is normal for unsigned executables

### Antivirus blocks .exe
- Some antivirus may flag PyInstaller executables
- This is a false positive
- Add exception if needed

## Distribution

To distribute Desktop Bouncer:

**Option 1: Share the .exe** (Simplest)
- Just send `Desktop Bouncer.exe`
- No installation needed
- ~20-30 MB file

**Option 2: Share the Python version**
- Use `Desktop-Bouncer-v1.0.zip`
- Requires Python installation
- ~20 KB file

## Advanced Options

You can customize the build in `build_exe.py`:

- Change the exe name
- Add/remove hidden imports
- Modify icon
- Add data files
- Set version info

## Clean Build

To do a completely clean build:

1. Delete `build/` and `dist/` folders
2. Delete `Desktop Bouncer.spec` file
3. Run `BUILD_EXE.bat` again

## Notes

- The .exe is Windows-only
- First launch extracts to `%TEMP%` folder
- Config files save to exe's directory
- Custom images/sounds work normally

---

**Ready to build?** Just double-click `BUILD_EXE.bat`!

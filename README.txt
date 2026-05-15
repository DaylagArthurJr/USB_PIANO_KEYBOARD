==========================================
      USB PIANO MIDI KEYBOARD v1.0
==========================================

HOW TO INSTALL AND RUN:
1. Install Python: Ensure you have Python 3.11.9 (32-bit) installed. ALSO CHECK add to Python.exe to PATH upon INSTALLING.
2. Install Dependencies: Open your terminal in this folder and run:

Bash
pip install -r requirements.txt

#note This will automatically install pygame, numpy and pyinstaller.

3. Install Hardware Driver: Run the CH341PAR.EXE installer to ensure Windows recognizes your USB interface.
4. Then go to /usb_piano then run main.py or you just simply can run the package at /dist folder then USB_PIANO_MIDI_KEYBOARD.exe

FOR NON-TECHY PEOPLE:
1.  Just run USB_Piano_Keyboard_Setup.exe

QUICK START:
1. Plug in your CH341A USB Interface.
2. Ensure you have installed the "CH341PAR" (Parallel) driver.
4. Run "USB_PIANO_MIDI_KEYBOARD.exe".  (path: /dist where you can find .exe)

IMPORTANT TECHNICAL NOTES:
--------------------------
1. DRIVER: You MUST install the CH341 Parallel driver (not just the Serial one).
2. ARCHITECTURE: This system is built for 32-bit compatibility. 
   - If running from source: Use Python 3.11 (32-bit).
   - If using the EXE: It is already bundled for you.
3. FILES: Do not move the CH341DLL.DLL out of this folder.

TROUBLESHOOTING:
- "Win32 application" error: You are trying to use a 64-bit Python with a 32-bit DLL.
- "Device not found": Check your USB connection and driver installation in Device Manager.
- Only use Python 3.11 (32-bit) as an interpreter. This is the only ch341 compatible-friendly-version working with python.  If you were in VS Code you can simply Ctrl+Shift+P to change the >Python interpreter.

NOTE TO DEVELOPERS AND DISTRIBUTOR:
-------------------------
Making changes, modding, distribution of the package is allowed.  You have permission from the owner, just dont forget to credit.  Thank you have fun with the project!


CREDIT/s:
Arthur Jr. C. Daylag (Developer/Owner)
Github Profile: https://github.com/DaylagArthurJr
All right reserved 2026.


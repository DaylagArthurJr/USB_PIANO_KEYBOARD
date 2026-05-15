from setuptools import setup, find_packages

setup(
    name="usb_piano_midi_keyboard",
    version="1.0.0",
    packages=find_packages(),
    install_requires=[
        "pygame",
        "numpy",
    ],
    entry_points={
        "console_scripts": [
            "usb-piano = usb_piano.main:main",
        ],
    },
    author="Your Name",
    description="A CH341A Interface Parallel Keyboard System",
)
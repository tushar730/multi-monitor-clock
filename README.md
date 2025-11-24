# Multi-Monitor Dancing Cat Clock

A beautiful, feature-rich digital clock application designed for dual/multi-monitor setups with a dancing cat that reacts to music, animated backgrounds, and real-time audio equalizer visualization.

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## 🎯 Features

### Core Functionality
- **Multi-Monitor Support**: Automatically detects and displays on all connected monitors
- **Full-Screen Display**: Immersive full-screen clock on each monitor
- **Smooth Animations**: Optimized for high refresh rate displays (60Hz, 165Hz, etc.)
- **Real-Time Clock**: Large, easy-to-read time and date display

### Visual Effects
- **Animated Background**: Smooth particle animation system
- **Dynamic Color Themes**: Automatic color transitions based on time of day
- **Star/Moon Indicator**: Visual indicator for day/night cycle

### Audio Visualization
- **Real-Time Equalizer**: Beautiful frequency spectrum visualization from microphone input
- **Deep Color Gradients**: Optimized for large screens in dark rooms
- **Mirrored Bars**: Symmetrical equalizer display with glow effects

### Dancing Cat Animation
- **Music-Reactive**: Cat dances when music is detected, stops when music stops
- **Multiple Dance Styles**: 
  - Bounce Dance
  - Sway Dance
  - Spin Dance
  - Jump Dance
- **Realistic Appearance**: Enhanced cat drawing with detailed features:
  - Proper proportions
  - Detailed ears, eyes, nose, mouth
  - Whiskers and paw pads
  - Tapered tail with smooth animation
  - Gradient shading and shadows
- **Smooth State Transitions**: Idle, dancing, and transitioning states
- **Sprite Support**: Optional sprite-based animation (if sprite images are provided)

## 📋 Requirements

### System Requirements
- Python 3.8 or higher
- Linux (tested on Ubuntu/Debian)
- Multiple monitors connected
- Microphone (optional, for equalizer feature)

### Python Dependencies
- `tkinter` (usually included with Python)
- `pyaudio` - For audio input capture
- `numpy` - For FFT audio processing
- `Pillow` (PIL) - For sprite image support (optional)

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/yourusername/multi-monitor-dancing-cat-clock.git
cd multi-monitor-dancing-cat-clock
```

### 2. Install System Dependencies

#### For Ubuntu/Debian:
```bash
# Install PortAudio (required for pyaudio)
sudo apt-get update
sudo apt-get install portaudio19-dev python3-pyaudio

# Install Python dependencies
pip3 install -r requirements.txt
```

#### For other Linux distributions:
Install `portaudio` development libraries using your package manager, then:
```bash
pip3 install -r requirements.txt
```

### 3. Verify Installation
```bash
python3 clock.py
```

## 💻 Usage

### Basic Usage
Simply run the application:
```bash
python3 clock.py
```

The application will:
1. Automatically detect all connected monitors
2. Create a full-screen clock window on each monitor
3. Display the current time and date
4. Show animated background particles
5. Display the dancing cat (centered on screen)
6. Show equalizer visualization when audio is detected

### Exiting the Application
- Press `Escape` key or `Alt+F4` to close the application
- The cursor is hidden by default for a cleaner display

## 🖥️ Multi-Monitor Support

### Automatic Detection
The application automatically detects all connected monitors using Tkinter's screen detection:
- Detects monitor count and positions
- Creates a separate clock window for each monitor
- Each window operates independently with its own:
  - Time display
  - Background animation
  - Cat animation
  - Equalizer visualization

### Monitor Configuration
- **Primary Monitor**: First detected monitor
- **Secondary Monitor(s)**: Additional monitors are automatically detected
- **Positioning**: Windows are positioned based on system monitor arrangement
- **Resolution**: Supports any resolution (tested up to 4K)

### High Refresh Rate Support
- Optimized for 60Hz, 120Hz, 165Hz, and higher refresh rates
- Smooth 125 FPS animation updates
- Adaptive frame timing for consistent performance

## 🎨 Configuration

### Audio Settings
The equalizer uses default audio settings:
- **Sample Rate**: 44100 Hz
- **Chunk Size**: 1024 samples
- **Channels**: Mono (1 channel)
- **Format**: 16-bit integer

### Cat Animation Settings
- **Music Threshold**: 0.05 (amplitude level to trigger dancing)
- **Dance Style Change**: Randomly changes every 3-5 seconds
- **Idle Animation**: Subtle breathing and tail flick when no music

### Display Settings
- **Update Rate**: ~8ms (125 FPS)
- **Particle Count**: Configurable per monitor
- **Color Themes**: Automatic day/night transitions

## 🎵 Audio Equalizer

### Features
- **Real-Time Visualization**: Updates at 125 FPS
- **Frequency Bands**: 32 frequency bars
- **Mirrored Display**: Symmetrical visualization
- **Deep Colors**: Optimized for dark room viewing
- **Glow Effects**: Smooth gradient effects on bars

### Microphone Setup
1. Ensure your microphone is connected and working
2. The application will automatically use the default input device
3. Adjust your system microphone volume for best results
4. The equalizer will show activity when audio is detected

### Troubleshooting Audio
If the equalizer doesn't work:
```bash
# Check if microphone is detected
arecord -l

# Test microphone
arecord -d 5 test.wav
aplay test.wav
```

## 🐱 Dancing Cat

### Animation States
- **Idle**: Subtle breathing animation, slow tail flick
- **Dancing**: Active dancing with selected style
- **Transitioning**: Smooth transition between states

### Dance Styles
1. **Bounce Dance**: Up and down bouncing with ear wiggles
2. **Sway Dance**: Side-to-side body swaying with tail following
3. **Spin Dance**: Rotating body with tail spiral
4. **Jump Dance**: Big jumps with all limbs extended

### Sprite Support (Optional)
To use sprite-based animation:
1. Create a `cat_sprites/` directory in the project root
2. Add sprite images following the naming convention:
   - `idle_0.png`, `idle_1.png`, ... (for idle animation)
   - `bounce_0.png`, `bounce_1.png`, ... (for bounce dance)
   - `sway_0.png`, `sway_1.png`, ... (for sway dance)
   - `spin_0.png`, `spin_1.png`, ... (for spin dance)
   - `jump_0.png`, `jump_1.png`, ... (for jump dance)
3. If sprites are not found, the application falls back to enhanced canvas drawing

## 🛠️ Troubleshooting

### Common Issues

#### ALSA Warnings
```
ALSA lib pcm_dmix.c:1032:(snd_pcm_dmix_open) unable to open slave
```
These are harmless warnings. The application will still work, but the equalizer may not function if audio devices aren't properly configured.

#### Audio Not Working
1. Check microphone permissions
2. Verify microphone is selected as default input device
3. Test with `arecord` command
4. Install/update `portaudio` if needed

#### Clock Not Displaying on All Monitors
1. Verify all monitors are detected by the system
2. Check monitor arrangement in system settings
3. Ensure monitors are enabled and not in sleep mode

#### Performance Issues
- Reduce particle count in code if needed
- Close other resource-intensive applications
- Ensure graphics drivers are up to date

#### Cat Not Dancing
- Check microphone is working and picking up audio
- Verify music threshold isn't too high
- Ensure audio input volume is sufficient

## 📁 Project Structure

```
multi-monitor-dancing-cat-clock/
├── clock.py              # Main application file
├── requirements.txt      # Python dependencies
├── README.md            # This file
├── cat_sprites/         # Optional sprite images (create if using sprites)
└── .gitignore          # Git ignore file
```

## 🔧 Development

### Code Structure
- `ClockApp`: Main application class
- `detect_monitors()`: Multi-monitor detection
- `create_clock_window()`: Window creation and setup
- `update_time()`: Main animation loop
- `draw_animated_background()`: Particle system
- `draw_equalizer()`: Audio visualization
- `draw_cat()`: Cat animation system
- `draw_enhanced_cat()`: Realistic cat rendering
- `get_dance_animations()`: Dance style calculations

### Adding Features
The code is modular and easy to extend:
- Add new dance styles in `get_dance_animations()`
- Modify particle system in `draw_animated_background()`
- Customize colors in theme sections
- Add new visual effects in drawing functions

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Built with Python and Tkinter
- Audio processing using PyAudio and NumPy
- Inspired by modern digital clock displays

## 📧 Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review the troubleshooting section

## 🎯 Future Enhancements

Potential features for future versions:
- [ ] Customizable themes and colors
- [ ] Configurable cat appearance
- [ ] Additional dance styles
- [ ] Network time synchronization
- [ ] Alarm functionality
- [ ] Weather integration
- [ ] Custom particle effects
- [ ] Configuration file support

---

**Enjoy your dancing cat clock! 🐱⏰🎵**


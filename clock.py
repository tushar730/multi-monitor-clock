import tkinter as tk
from datetime import datetime
import random
import math
import threading
import queue
import os
try:
    import pyaudio
    import numpy as np
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False
    print("Warning: pyaudio or numpy not available. Audio equalizer will be disabled.")
    print("Install with: pip install pyaudio numpy")

try:
    from PIL import Image, ImageTk, ImageDraw, ImageFilter
    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False
    print("Warning: Pillow not available. Cat will use enhanced canvas drawing.")


def hex_to_rgb(hex_color):
    """Convert hex color to RGB tuple"""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    """Convert RGB tuple to hex color"""
    return '#{:02x}{:02x}{:02x}'.format(int(rgb[0]), int(rgb[1]), int(rgb[2]))


def interpolate_color(color1, color2, factor):
    """Interpolate between two colors (hex strings)"""
    factor = max(0.0, min(1.0, factor))  # Clamp between 0 and 1
    rgb1 = hex_to_rgb(color1)
    rgb2 = hex_to_rgb(color2)
    r = rgb1[0] + (rgb2[0] - rgb1[0]) * factor
    g = rgb1[1] + (rgb2[1] - rgb1[1]) * factor
    b = rgb1[2] + (rgb2[2] - rgb1[2]) * factor
    return rgb_to_hex((r, g, b))


def get_time_factor(hour, minute):
    """Get interpolation factor (0.0 to 1.0) based on time of day
    0.0 = night (6 PM - 6 AM), 1.0 = day (6 AM - 6 PM)
    """
    total_minutes = hour * 60 + minute
    
    # Day period: 6 AM (360 min) to 6 PM (1080 min)
    if 360 <= total_minutes < 1080:
        # Map 360-1080 to 0.0-1.0
        return (total_minutes - 360) / 720.0
    elif total_minutes >= 1080:
        # Evening: 6 PM to midnight, transition from day to night
        # Map 1080-1440 to 1.0-0.0
        return 1.0 - (total_minutes - 1080) / 360.0
    else:
        # Night: midnight to 6 AM
        # Map 0-360 to 0.0-0.0 (stays at night)
        return 0.0


class ClockApp:
    def __init__(self):
        self.root_windows = []
        self.canvases = []
        self.main_frames = []
        self.time_containers = []
        self.time_wrappers = []
        self.indicator_frames = []
        self.date_frames = []
        self.time_labels = []
        self.time_shadow_labels = []
        self.date_labels = []
        self.indicator_labels = []
        self.current_time = ""
        self.current_date = ""
        self.current_indicator = ""
        
        # Cat animation
        self.cat_canvases = []
        self.cat_animation_states = []
        self.cat_sprites = {}  # Store loaded sprites
        self.use_sprites = False  # Flag to use sprites or canvas
        self.sprite_base_path = os.path.join(os.path.dirname(__file__), 'cat_sprites')
        
        # Try to load sprites
        if PILLOW_AVAILABLE:
            self.load_cat_sprites()
        
        # Animation states
        self.animation_states = []
        
        # Color themes - black background with animated effects
        self.bg_color = "#000000"        # Pure black background
        self.day_text = "#ffffff"        # White
        self.night_text = "#e8e8e8"      # Light gray
        self.day_glow = "#64b5f6"        # Light blue glow
        self.night_glow = "#ffd700"      # Gold glow
        
        # Animation particles for background
        self.particles = []  # One list per window
        
        # Gradient cache
        self.gradient_cache = {}
        
        # Audio equalizer
        self.eq_canvases = []
        self.audio_queue = queue.Queue()
        self.audio_data = None
        self.audio_thread = None
        self.audio_running = False
        self.eq_bars = []  # Current bar heights (smoothed)
        self.eq_targets = []  # Target bar heights from audio
        self.num_bars = 16  # Number of frequency bands
        
        # Initialize audio if available
        self.audio_available = AUDIO_AVAILABLE
        if self.audio_available:
            self.init_audio()
        
        # Detect monitors
        self.detect_monitors()
        
        # Start the clock update
        self.update_time()
    
    def init_audio(self):
        """Initialize audio capture"""
        try:
            self.audio = pyaudio.PyAudio()
            self.sample_rate = 44100
            self.chunk_size = 4096
            self.channels = 1
            self.format = pyaudio.paInt16
            
            # Initialize bar heights
            self.eq_bars = [0.0] * self.num_bars
            self.eq_targets = [0.0] * self.num_bars
            
            # Start audio capture thread
            self.audio_running = True
            self.audio_thread = threading.Thread(target=self.audio_capture_thread, daemon=True)
            self.audio_thread.start()
        except Exception as e:
            print(f"Audio initialization failed: {e}")
            self.audio_available = False
    
    def audio_capture_thread(self):
        """Audio capture thread - runs in background"""
        try:
            stream = self.audio.open(
                format=self.format,
                channels=self.channels,
                rate=self.sample_rate,
                input=True,
                frames_per_buffer=self.chunk_size
            )
            
            while self.audio_running:
                try:
                    data = stream.read(self.chunk_size, exception_on_overflow=False)
                    audio_array = np.frombuffer(data, dtype=np.int16)
                    
                    # Perform FFT
                    fft = np.fft.rfft(audio_array)
                    fft_magnitude = np.abs(fft)
                    
                    # Convert to frequency bands
                    num_samples = len(fft_magnitude)
                    bands = []
                    
                    # Divide frequency spectrum into bands (logarithmic distribution)
                    for i in range(self.num_bars):
                        # Logarithmic band distribution
                        start = int(num_samples * (i / self.num_bars) ** 1.5)
                        end = int(num_samples * ((i + 1) / self.num_bars) ** 1.5)
                        end = min(end, num_samples)
                        
                        if end > start:
                            band_energy = np.mean(fft_magnitude[start:end])
                            # Normalize and apply logarithmic scaling
                            normalized = min(1.0, np.log10(1 + band_energy / 1000) / 3.0)
                            bands.append(normalized)
                        else:
                            bands.append(0.0)
                    
                    # Update target heights
                    self.eq_targets = bands
                    
                except Exception as e:
                    # Silently handle errors to keep thread running
                    pass
                    
        except Exception as e:
            print(f"Audio capture error: {e}")
        finally:
            if hasattr(self, 'audio'):
                try:
                    stream.stop_stream()
                    stream.close()
                except:
                    pass
    
    def detect_monitors(self):
        """Detect all monitors and create windows for each"""
        temp_root = tk.Tk()
        temp_root.withdraw()
        temp_root.update_idletasks()
        
        virtual_width = temp_root.winfo_screenwidth()
        virtual_height = temp_root.winfo_screenheight()
        
        monitors = []
        typical_single_width = 1920
        
        # Detect monitor configuration
        if virtual_width >= typical_single_width * 1.5:
            # Likely dual monitor side-by-side
            monitors.append({
                'x': 0,
                'y': 0,
                'width': virtual_width // 2,
                'height': virtual_height
            })
            monitors.append({
                'x': virtual_width // 2,
                'y': 0,
                'width': virtual_width // 2,
                'height': virtual_height
            })
        elif virtual_height >= typical_single_width * 1.5:
            # Likely dual monitor stacked vertically
            monitors.append({
                'x': 0,
                'y': 0,
                'width': virtual_width,
                'height': virtual_height // 2
            })
            monitors.append({
                'x': 0,
                'y': virtual_height // 2,
                'width': virtual_width,
                'height': virtual_height // 2
            })
        else:
            # Single monitor
            monitors.append({
                'x': 0,
                'y': 0,
                'width': virtual_width,
                'height': virtual_height
            })
        
        temp_root.destroy()
        
        # Create windows for each detected monitor
        for monitor in monitors:
            self.create_clock_window(
                monitor['x'], monitor['y'],
                monitor['width'], monitor['height']
            )
    
    def load_cat_sprites(self):
        """Load cat sprite images if available"""
        if not PILLOW_AVAILABLE:
            return
        
        # Check for sprite directory
        if not os.path.exists(self.sprite_base_path):
            os.makedirs(self.sprite_base_path, exist_ok=True)
            # Create a README in the sprite directory
            readme_path = os.path.join(self.sprite_base_path, 'README.txt')
            with open(readme_path, 'w') as f:
                f.write("""Cat Sprite Directory

Place your cat sprite images here. Supported formats: PNG, GIF

Naming convention:
- idle_0.png, idle_1.png, ... (idle animation frames)
- dance_bounce_0.png, dance_bounce_1.png, ... (bounce dance frames)
- dance_sway_0.png, dance_sway_1.png, ... (sway dance frames)
- dance_spin_0.png, dance_spin_1.png, ... (spin dance frames)
- dance_jump_0.png, dance_jump_1.png, ... (jump dance frames)

Or use a sprite sheet:
- cat_spritesheet.png (with frames arranged in a grid)

If no sprites are found, the enhanced canvas drawing will be used.
""")
            return
        
        # Try to load sprites
        sprite_files = {}
        dance_styles = ['bounce', 'sway', 'spin', 'jump']
        
        # Check for individual frame files
        for style in ['idle'] + dance_styles:
            frames = []
            frame_num = 0
            while True:
                if style == 'idle':
                    filename = f'idle_{frame_num}.png'
                else:
                    filename = f'dance_{style}_{frame_num}.png'
                
                filepath = os.path.join(self.sprite_base_path, filename)
                if os.path.exists(filepath):
                    try:
                        img = Image.open(filepath)
                        # Convert to RGBA if needed
                        if img.mode != 'RGBA':
                            img = img.convert('RGBA')
                        frames.append(ImageTk.PhotoImage(img))
                    except Exception as e:
                        print(f"Warning: Could not load sprite {filename}: {e}")
                        break
                    frame_num += 1
                else:
                    break
            
            if frames:
                sprite_files[style] = frames
        
        # Check for sprite sheet
        sprite_sheet_path = os.path.join(self.sprite_base_path, 'cat_spritesheet.png')
        if os.path.exists(sprite_sheet_path) and not sprite_files:
            # Try to load sprite sheet (would need parsing logic)
            pass
        
        if sprite_files:
            self.cat_sprites = sprite_files
            self.use_sprites = True
            print(f"Loaded cat sprites: {list(sprite_files.keys())}")
        else:
            print("No cat sprites found. Using enhanced canvas drawing.")
            self.use_sprites = False
    
    def create_clock_window(self, x, y, width, height):
        """Create a clock window at specified position and size"""
        root = tk.Tk()
        root.title("Digital Clock")
        
        root.geometry(f"{width}x{height}+{x}+{y}")
        root.attributes('-fullscreen', True)
        root.config(cursor='none', bg='black')
        
        # Create canvas for animated background
        canvas = tk.Canvas(root, highlightthickness=0, bg='black')
        canvas.pack(fill='both', expand=True)
        
        # Create main container frame (on top of canvas)
        main_frame = tk.Frame(root, bg='black')
        main_frame.place(relx=0.5, rely=0.5, anchor='center')
        main_frame.lift()  # Ensure it's above the canvas
        
        # Time frame - simplified like date frame
        time_container = tk.Frame(main_frame, bg='black')
        time_container.pack(fill='x', pady=10)
        
        # Main time label (simple, like date label)
        time_label = tk.Label(
            time_container,
            font=('Helvetica', 72, 'bold'),
            bg='black',
            fg='white',
            text='00:00:00 AM'
        )
        time_label.pack()
        
        # Shadow labels for glow effect (simplified - create but position later)
        shadow_labels = []
        offsets = [(0, 0, 0.4), (-2, -2, 0.3), (2, 2, 0.3)]
        for offset_x, offset_y, alpha in offsets:
            shadow_label = tk.Label(
                time_container,
                font=('Helvetica', 72, 'bold'),
                bg='black',
                fg='#000000',
                text='00:00:00 AM'
            )
            shadow_labels.append((shadow_label, offset_x, offset_y, alpha))
        
        # Store time_wrapper reference for shadow positioning
        time_wrapper = time_container
        
        # Indicator frame
        indicator_frame = tk.Frame(main_frame, bg='black')
        indicator_frame.pack(fill='x', pady=10)
        indicator_label = tk.Label(
            indicator_frame,
            font=('Helvetica', 48),
            bg='black',
            fg='white'
        )
        indicator_label.pack()
        
        # Date frame
        date_frame = tk.Frame(main_frame, bg='black')
        date_frame.pack(fill='x', pady=10)
        date_label = tk.Label(
            date_frame,
            font=('Helvetica', 28),
            bg='black',
            fg='white'
        )
        date_label.pack()
        
        # Cat canvas (dancing cat animation)
        cat_canvas = tk.Canvas(main_frame, highlightthickness=0, bg='black', height=120, width=200)
        cat_canvas.pack(pady=5)
        cat_canvas.update_idletasks()  # Ensure canvas is sized
        
        # Equalizer canvas (at bottom)
        eq_canvas = tk.Canvas(root, highlightthickness=0, bg='black', height=200)
        eq_canvas.pack(side='bottom', fill='x', padx=0, pady=0)
        eq_canvas.update_idletasks()  # Ensure canvas is sized
        
        # Bind keys to exit (only for the first window)
        if len(self.root_windows) == 0:
            root.bind('<Escape>', lambda e: self.close_all())
            root.bind('<Key-q>', lambda e: self.close_all())
            root.bind('<Button-1>', lambda e: self.close_all())
        
        # Store references
        self.root_windows.append(root)
        self.canvases.append(canvas)
        self.eq_canvases.append(eq_canvas)
        self.cat_canvases.append(cat_canvas)
        self.main_frames.append(main_frame)
        self.time_containers.append(time_container)
        self.time_wrappers.append(time_wrapper)
        self.indicator_frames.append(indicator_frame)
        self.date_frames.append(date_frame)
        self.time_labels.append(time_label)
        self.time_shadow_labels.append(shadow_labels)
        self.date_labels.append(date_label)
        self.indicator_labels.append(indicator_label)
        
        # Initialize cat animation state with state machine (no movement - stays centered)
        self.cat_animation_states.append({
            'state': 'idle',  # 'idle', 'dancing', 'transitioning'
            'dance_style': 0,  # 0-3: bounce, sway, spin, jump
            'dance_phase': 0.0,  # Animation phase (0 to 2*pi)
            'idle_phase': 0.0,  # Idle animation phase
            'style_change_timer': 0.0,  # Timer for style changes
            'transition_progress': 0.0,  # 0.0 to 1.0 for smooth transitions
            'last_music_amplitude': 0.0
        })
        
        # Initialize animation state (only for seconds pulse)
        self.animation_states.append({
            'seconds_pulse': 0.0,  # Pulse animation for seconds (0.0 to 1.0)
            'last_second': -1  # Track last second for pulse effect
        })
        
        # Initialize particles for this window
        window_particles = []
        num_particles = 50
        for _ in range(num_particles):
            window_particles.append({
                'x': random.randint(0, width),
                'y': random.randint(0, height),
                'vx': random.uniform(-0.5, 0.5),
                'vy': random.uniform(-0.5, 0.5),
                'size': random.uniform(1, 3),
                'opacity': random.uniform(0.1, 0.3)
            })
        self.particles.append(window_particles)
    
    def draw_animated_background(self, canvas, width, height, window_index):
        """Draw animated particle background on black canvas"""
        canvas.delete('particle')
        canvas.config(bg=self.bg_color)
        
        # Update and draw particles
        particles = self.particles[window_index]
        for particle in particles:
            # Update position
            particle['x'] += particle['vx']
            particle['y'] += particle['vy']
            
            # Wrap around edges
            if particle['x'] < 0:
                particle['x'] = width
            elif particle['x'] > width:
                particle['x'] = 0
            if particle['y'] < 0:
                particle['y'] = height
            elif particle['y'] > height:
                particle['y'] = 0
            
            # Draw particle with varying opacity
            opacity = int(255 * particle['opacity'])
            color = f'#{opacity:02x}{opacity:02x}{opacity:02x}'
            size = int(particle['size'])
            canvas.create_oval(
                particle['x'] - size, particle['y'] - size,
                particle['x'] + size, particle['y'] + size,
                fill=color, outline=color, tags='particle'
            )
        
        # Draw connecting lines between nearby particles
        for i, p1 in enumerate(particles):
            for p2 in particles[i+1:]:
                dx = p1['x'] - p2['x']
                dy = p1['y'] - p2['y']
                dist = (dx*dx + dy*dy) ** 0.5
                if dist < 150:  # Connect particles within 150 pixels
                    opacity = int(20 * (1 - dist/150))
                    color = f'#{opacity:02x}{opacity:02x}{opacity:02x}'
                    canvas.create_line(p1['x'], p1['y'], p2['x'], p2['y'],
                                     fill=color, width=1, tags='particle')
    
    def draw_equalizer(self, canvas, width, height, window_index):
        """Draw audio equalizer visualization"""
        if not self.audio_available:
            return
        
        canvas.delete('eq')
        canvas.config(bg='black', height=height)
        
        # Smooth bar transitions
        smoothing = 0.15  # Smoothing factor
        for i in range(self.num_bars):
            # Smooth transition to target
            self.eq_bars[i] += (self.eq_targets[i] - self.eq_bars[i]) * smoothing
            # Decay when no audio
            if self.eq_targets[i] < 0.01:
                self.eq_bars[i] *= 0.95
        
        # Calculate bar dimensions
        bar_width = (width - 20) / (self.num_bars * 2)  # Space for mirrored bars
        bar_spacing = bar_width * 0.1
        bar_width = bar_width - bar_spacing
        max_height = height - 20
        
        center_x = width / 2
        
        # Draw mirrored bars
        for i in range(self.num_bars):
            bar_height = self.eq_bars[i] * max_height
            
            # Calculate position (mirrored from center)
            left_x = center_x - (self.num_bars - i) * (bar_width + bar_spacing) - bar_width
            right_x = center_x + (i + 1) * (bar_width + bar_spacing)
            
            # Color based on frequency and amplitude (deep colors for dark room)
            # Lower frequencies (left) = deep blues/purples
            # Higher frequencies (right) = cyans/blues
            freq_factor = i / self.num_bars
            amplitude = self.eq_bars[i]
            
            # Deep gradient colors: dark blue -> purple -> cyan
            if freq_factor < 0.33:
                # Low frequencies: deep blue to purple
                color = interpolate_color("#0000ff", "#8b00ff", freq_factor * 3)
            elif freq_factor < 0.66:
                # Mid frequencies: purple to magenta
                color = interpolate_color("#8b00ff", "#ff00ff", (freq_factor - 0.33) * 3)
            else:
                # High frequencies: magenta to cyan
                color = interpolate_color("#ff00ff", "#00ffff", (freq_factor - 0.66) * 3)
            
            # Brighten based on amplitude
            color_rgb = hex_to_rgb(color)
            brightness = 0.3 + amplitude * 0.7  # Range from 30% to 100% brightness
            final_color = rgb_to_hex((
                int(color_rgb[0] * brightness),
                int(color_rgb[1] * brightness),
                int(color_rgb[2] * brightness)
            ))
            
            # Add glow effect for higher amplitudes (draw first, behind main bars)
            if amplitude > 0.3:
                glow_intensity = (amplitude - 0.3) * 0.4
                glow_color = rgb_to_hex((
                    min(255, int(color_rgb[0] * brightness * (1 + glow_intensity))),
                    min(255, int(color_rgb[1] * brightness * (1 + glow_intensity))),
                    min(255, int(color_rgb[2] * brightness * (1 + glow_intensity)))
                ))
                # Glow bars (slightly larger, drawn first so they appear behind)
                # Draw multiple layers for better glow effect
                for offset in [3, 2, 1]:
                    glow_alpha = 0.3 / offset  # Fade with distance
                    glow_final = rgb_to_hex((
                        int(hex_to_rgb(glow_color)[0] * glow_alpha),
                        int(hex_to_rgb(glow_color)[1] * glow_alpha),
                        int(hex_to_rgb(glow_color)[2] * glow_alpha)
                    ))
                    canvas.create_rectangle(
                        left_x - offset, height - 10 - bar_height - offset,
                        left_x + bar_width + offset, height - 10 + offset,
                        fill=glow_final, outline='', tags='eq'
                    )
                    canvas.create_rectangle(
                        right_x - offset, height - 10 - bar_height - offset,
                        right_x + bar_width + offset, height - 10 + offset,
                        fill=glow_final, outline='', tags='eq'
                    )
            
            # Draw main bars (on top of glow)
            canvas.create_rectangle(
                left_x, height - 10 - bar_height,
                left_x + bar_width, height - 10,
                fill=final_color, outline=final_color, tags='eq'
            )
            
            canvas.create_rectangle(
                right_x, height - 10 - bar_height,
                right_x + bar_width, height - 10,
                fill=final_color, outline=final_color, tags='eq'
            )
    
    def get_dance_animations(self, cat_state, music_amplitude, dance_style):
        """Get animation values for different dance styles"""
        phase = cat_state['dance_phase']
        intensity = music_amplitude
        
        if dance_style == 0:  # Bounce Dance
            bounce = math.sin(phase * 2) * (8 + intensity * 20)
            ear_tilt = math.sin(phase * 3) * (15 + intensity * 25)
            tail_swing = math.sin(phase * 1.5) * (10 + intensity * 20)
            body_sway = 0
            body_rotation = 0
            paw_lift = [math.sin(phase * 2) * (3 + intensity * 8), 
                       -math.sin(phase * 2) * (3 + intensity * 8)]
        elif dance_style == 1:  # Sway Dance
            bounce = math.sin(phase * 0.5) * (2 + intensity * 5)
            ear_tilt = math.sin(phase * 2) * (8 + intensity * 15)
            tail_swing = math.sin(phase * 1.2) * (25 + intensity * 35)
            body_sway = math.sin(phase * 1.5) * (8 + intensity * 15)
            body_rotation = math.sin(phase * 1.5) * (5 + intensity * 10)
            paw_lift = [0, 0]
        elif dance_style == 2:  # Spin Dance
            bounce = math.sin(phase * 1.5) * (3 + intensity * 8)
            ear_tilt = math.sin(phase * 4) * (10 + intensity * 20)
            tail_swing = phase * 30  # Continuous rotation
            body_sway = 0
            body_rotation = phase * 20
            paw_lift = [math.sin(phase * 3) * (2 + intensity * 5),
                       math.sin(phase * 3 + math.pi) * (2 + intensity * 5)]
        else:  # Jump Dance (style 3)
            bounce = abs(math.sin(phase * 1.2)) * (12 + intensity * 25)
            ear_tilt = math.sin(phase * 2.5) * (20 + intensity * 30)
            tail_swing = math.sin(phase * 1.8) * (20 + intensity * 30)
            body_sway = 0
            body_rotation = 0
            paw_lift = [abs(math.sin(phase * 1.2)) * (5 + intensity * 12),
                       abs(math.sin(phase * 1.2)) * (5 + intensity * 12)]
        
        return {
            'bounce': bounce,
            'ear_tilt': ear_tilt,
            'tail_swing': tail_swing,
            'body_sway': body_sway,
            'body_rotation': body_rotation,
            'paw_lift': paw_lift
        }
    
    def draw_cat(self, canvas, width, height, window_index):
        """Draw realistic dancing cat with movement, walking, and jumping"""
        canvas.delete('cat')
        canvas.config(bg='black', width=width, height=height)
        
        cat_state = self.cat_animation_states[window_index]
        
        # Get music amplitude (average of all bars)
        music_amplitude = 0.0
        if self.audio_available and len(self.eq_bars) > 0:
            music_amplitude = sum(self.eq_bars) / len(self.eq_bars)
        
        # State machine logic (no movement - cat stays centered)
        MUSIC_THRESHOLD = 0.05
        
        if music_amplitude > MUSIC_THRESHOLD:
            # Music detected
            if cat_state['state'] == 'idle':
                cat_state['state'] = 'transitioning'
                cat_state['transition_progress'] = 0.0
            elif cat_state['state'] == 'transitioning':
                cat_state['transition_progress'] += 0.1
                if cat_state['transition_progress'] >= 1.0:
                    cat_state['state'] = 'dancing'
                    cat_state['transition_progress'] = 0.0
            
            if cat_state['state'] == 'dancing':
                # Update dance phase
                cat_state['dance_phase'] += 0.15 + music_amplitude * 0.25
                if cat_state['dance_phase'] > 2 * math.pi:
                    cat_state['dance_phase'] -= 2 * math.pi
                
                # Change dance style every 3-5 seconds
                cat_state['style_change_timer'] += 0.008  # ~8ms per frame
                if cat_state['style_change_timer'] > random.uniform(3.0, 5.0):
                    old_style = cat_state['dance_style']
                    cat_state['dance_style'] = random.randint(0, 3)
                    if old_style != cat_state['dance_style']:
                        cat_state['transition_progress'] = 0.0
                    cat_state['style_change_timer'] = 0.0
        else:
            # No music - go to idle
            if cat_state['state'] == 'dancing' or cat_state['state'] == 'transitioning':
                cat_state['state'] = 'transitioning'
                cat_state['transition_progress'] += 0.15
                if cat_state['transition_progress'] >= 1.0:
                    cat_state['state'] = 'idle'
                    cat_state['transition_progress'] = 0.0
                    cat_state['dance_phase'] = 0.0
            
            if cat_state['state'] == 'idle':
                # Idle animation - subtle breathing
                cat_state['idle_phase'] += 0.03
                if cat_state['idle_phase'] > 2 * math.pi:
                    cat_state['idle_phase'] -= 2 * math.pi
        
        # Get animation values based on state
        if cat_state['state'] == 'idle':
            # Idle: subtle breathing, slow tail flick
            bounce = math.sin(cat_state['idle_phase'] * 0.5) * 2
            ear_tilt = 0
            tail_swing = math.sin(cat_state['idle_phase'] * 0.3) * 5
            body_sway = 0
            body_rotation = 0
            paw_lift = [0, 0, 0, 0]
            anim_intensity = 0.0
        elif cat_state['state'] == 'transitioning':
            # Smooth transition between states
            if music_amplitude > MUSIC_THRESHOLD:
                # Transitioning to dance
                idle_bounce = math.sin(cat_state['idle_phase'] * 0.5) * 2
                dance_anims = self.get_dance_animations(cat_state, music_amplitude, cat_state['dance_style'])
                t = cat_state['transition_progress']
                bounce = idle_bounce * (1 - t) + dance_anims['bounce'] * t
                ear_tilt = dance_anims['ear_tilt'] * t
                tail_swing = (math.sin(cat_state['idle_phase'] * 0.3) * 5) * (1 - t) + dance_anims['tail_swing'] * t
                body_sway = dance_anims['body_sway'] * t
                body_rotation = dance_anims['body_rotation'] * t
                # Convert 2-paw format to 4-paw format
                paw_lift_2 = dance_anims['paw_lift']
                paw_lift = [paw_lift_2[0] * t, paw_lift_2[1] * t, paw_lift_2[0] * t, paw_lift_2[1] * t]
                anim_intensity = music_amplitude * t
            else:
                # Transitioning to idle
                dance_anims = self.get_dance_animations(cat_state, cat_state['last_music_amplitude'], cat_state['dance_style'])
                idle_bounce = math.sin(cat_state['idle_phase'] * 0.5) * 2
                t = 1.0 - cat_state['transition_progress']
                bounce = dance_anims['bounce'] * t + idle_bounce * (1 - t)
                ear_tilt = dance_anims['ear_tilt'] * t
                tail_swing = dance_anims['tail_swing'] * t + (math.sin(cat_state['idle_phase'] * 0.3) * 5) * (1 - t)
                body_sway = dance_anims['body_sway'] * t
                body_rotation = dance_anims['body_rotation'] * t
                # Convert 2-paw format to 4-paw format
                paw_lift_2 = dance_anims['paw_lift']
                paw_lift = [paw_lift_2[0] * t, paw_lift_2[1] * t, paw_lift_2[0] * t, paw_lift_2[1] * t]
                anim_intensity = cat_state['last_music_amplitude'] * t
        elif cat_state['state'] == 'dancing':
            dance_anims = self.get_dance_animations(cat_state, music_amplitude, cat_state['dance_style'])
            bounce = dance_anims['bounce']
            ear_tilt = dance_anims['ear_tilt']
            tail_swing = dance_anims['tail_swing']
            body_sway = dance_anims['body_sway']
            body_rotation = dance_anims['body_rotation']
            # Convert 2-paw format to 4-paw format for compatibility
            paw_lift_2 = dance_anims['paw_lift']
            paw_lift = [paw_lift_2[0], paw_lift_2[1], paw_lift_2[0], paw_lift_2[1]]
            anim_intensity = music_amplitude
        
        cat_state['last_music_amplitude'] = music_amplitude
        
        # Cat stays centered (no movement)
        center_x = width / 2
        center_y = height / 2 + bounce
        
        # Use sprites if available, otherwise use enhanced canvas
        if self.use_sprites and self.cat_sprites:
            self.draw_cat_with_sprites(canvas, center_x, center_y, cat_state, 
                                      music_amplitude, anim_intensity, bounce)
        else:
            # Enhanced canvas drawing
            base_color = "#cccccc"  # Light gray
            dark_color = "#999999"  # Darker gray for depth
            eye_color = "#00ff88" if anim_intensity > 0.1 else "#ffaa00"  # Green when dancing, orange when idle
            
            # Draw realistic cat with enhanced details (centered, no movement)
            self.draw_enhanced_cat(canvas, center_x, center_y, body_sway, body_rotation,
                                  ear_tilt, tail_swing, paw_lift, base_color, dark_color, eye_color, 1)
    
    def draw_cat_with_sprites(self, canvas, center_x, center_y, cat_state, 
                             music_amplitude, anim_intensity, bounce):
        """Draw cat using sprite images"""
        canvas.delete('cat')
        
        # Determine which sprite set to use
        if cat_state['state'] == 'idle':
            sprite_set = 'idle'
            frame_index = int((cat_state['idle_phase'] / (2 * math.pi)) * len(self.cat_sprites.get('idle', [])))
        else:
            style_names = ['bounce', 'sway', 'spin', 'jump']
            sprite_set = style_names[cat_state['dance_style']]
            # Calculate frame based on dance phase
            frame_index = int((cat_state['dance_phase'] / (2 * math.pi)) * len(self.cat_sprites.get(sprite_set, [])))
        
        # Get sprite frames
        frames = self.cat_sprites.get(sprite_set, [])
        if not frames:
            # Fallback to enhanced canvas
            self.draw_enhanced_cat(canvas, center_x, center_y, 0, 0, 0, 0, [0, 0],
                                  "#cccccc", "#999999", "#00ff88" if anim_intensity > 0.1 else "#ffaa00")
            return
        
        # Select frame
        frame_index = frame_index % len(frames)
        sprite = frames[frame_index]
        
        # Draw sprite centered
        sprite_x = center_x - sprite.width() / 2
        sprite_y = center_y - sprite.height() / 2 + bounce
        
        canvas.create_image(sprite_x, sprite_y, image=sprite, anchor='nw', tags='cat')
    
    def draw_enhanced_cat(self, canvas, center_x, center_y, body_sway, body_rotation,
                         ear_tilt, tail_swing, paw_lift, base_color, dark_color, eye_color, facing_direction=1):
        """Draw an enhanced realistic cat with better details, gradients, and shading"""
        # Apply facing direction (flip horizontally if facing left)
        # When facing left (facing_direction = -1), swap left/right
        is_flipped = (facing_direction < 0)
        
        # Realistic proportions
        head_radius = 18
        body_width = 35
        body_height = 25
        head_y = center_y - body_height/2 - head_radius * 0.7
        
        # Apply body rotation
        cos_r = math.cos(math.radians(body_rotation))
        sin_r = math.sin(math.radians(body_rotation))
        
        def rotate_point(x, y, cx, cy):
            """Rotate point around center"""
            dx, dy = x - cx, y - cy
            return (cx + dx * cos_r - dy * sin_r, cy + dx * sin_r + dy * cos_r)
        
        # Enhanced drawing with gradients and shadows
        body_x = center_x + body_sway
        head_x = body_x
        
        # Draw shadow first (for depth)
        shadow_offset = 2
        shadow_color = "#333333"
        canvas.create_oval(
            body_x - body_width/2 + shadow_offset, center_y - body_height/2 + shadow_offset,
            body_x + body_width/2 + shadow_offset, center_y + body_height/2 + shadow_offset,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        canvas.create_oval(
            head_x - head_radius + shadow_offset, head_y - head_radius + shadow_offset,
            head_x + head_radius + shadow_offset, head_y + head_radius + shadow_offset,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        
        # Draw body with gradient effect (lighter on top, darker on bottom)
        # Top highlight
        highlight_color = "#e0e0e0"
        canvas.create_oval(
            body_x - body_width/2 + 2, center_y - body_height/2 + 2,
            body_x + body_width/2 - 2, center_y - body_height/4,
            fill=highlight_color, outline="", tags='cat'
        )
        # Main body
        canvas.create_oval(
            body_x - body_width/2, center_y - body_height/2,
            body_x + body_width/2, center_y + body_height/2,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        
        # Draw head with gradient
        canvas.create_oval(
            head_x - head_radius + 1, head_y - head_radius + 1,
            head_x + head_radius - 1, head_y - head_radius/2,
            fill=highlight_color, outline="", tags='cat'
        )
        canvas.create_oval(
            head_x - head_radius, head_y - head_radius,
            head_x + head_radius, head_y + head_radius,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        
        # Draw enhanced realistic ears with better shading
        ear_base_width = 10
        ear_height = 14
        ear_tip_offset = 3
        
        # Left ear with shadow (swap if facing left)
        left_ear_base_x = head_x - 8 if not is_flipped else head_x + 8
        left_ear_base_y = head_y - head_radius + 2
        ear_offset_x = ear_tip_offset * math.cos(math.radians(ear_tilt))
        if is_flipped:
            ear_offset_x = -ear_offset_x
        left_ear_tip_x = left_ear_base_x - ear_offset_x
        left_ear_tip_y = left_ear_base_y - ear_height * math.sin(math.radians(30 + ear_tilt))
        
        # Ear shadow
        canvas.create_polygon(
            left_ear_base_x - ear_base_width/2 + 1, left_ear_base_y + 1,
            left_ear_base_x + ear_base_width/2 + 1, left_ear_base_y + 1,
            left_ear_tip_x + 1, left_ear_tip_y + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        # Main ear
        canvas.create_polygon(
            left_ear_base_x - ear_base_width/2, left_ear_base_y,
            left_ear_base_x + ear_base_width/2, left_ear_base_y,
            left_ear_tip_x, left_ear_tip_y,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        # Inner ear with gradient
        canvas.create_polygon(
            left_ear_base_x - ear_base_width/3, left_ear_base_y + 2,
            left_ear_base_x + ear_base_width/3, left_ear_base_y + 2,
            left_ear_tip_x + 1, left_ear_tip_y + 3,
            fill="#ffb6c1", outline="#ff91a4", width=1, tags='cat'
        )
        
        # Right ear with shadow (swap if facing left)
        right_ear_base_x = head_x + 8 if not is_flipped else head_x - 8
        right_ear_base_y = head_y - head_radius + 2
        ear_offset_x = ear_tip_offset * math.cos(math.radians(ear_tilt))
        if is_flipped:
            ear_offset_x = -ear_offset_x
        right_ear_tip_x = right_ear_base_x + ear_offset_x
        right_ear_tip_y = right_ear_base_y - ear_height * math.sin(math.radians(30 - ear_tilt))
        
        # Ear shadow
        canvas.create_polygon(
            right_ear_base_x - ear_base_width/2 + 1, right_ear_base_y + 1,
            right_ear_base_x + ear_base_width/2 + 1, right_ear_base_y + 1,
            right_ear_tip_x + 1, right_ear_tip_y + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        # Main ear
        canvas.create_polygon(
            right_ear_base_x - ear_base_width/2, right_ear_base_y,
            right_ear_base_x + ear_base_width/2, right_ear_base_y,
            right_ear_tip_x, right_ear_tip_y,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        # Inner ear with gradient
        canvas.create_polygon(
            right_ear_base_x - ear_base_width/3, right_ear_base_y + 2,
            right_ear_base_x + ear_base_width/3, right_ear_base_y + 2,
            right_ear_tip_x - 1, right_ear_tip_y + 3,
            fill="#ffb6c1", outline="#ff91a4", width=1, tags='cat'
        )
        
        # Draw realistic almond-shaped eyes (swap if facing left)
        eye_y = head_y - 3
        eye_spacing = 9
        eye_width = 6
        eye_height = 4
        
        left_eye_x = head_x - eye_spacing if not is_flipped else head_x + eye_spacing
        right_eye_x = head_x + eye_spacing if not is_flipped else head_x - eye_spacing
        
        # Left eye
        canvas.create_oval(
            left_eye_x - eye_width/2, eye_y - eye_height/2,
            left_eye_x + eye_width/2, eye_y + eye_height/2,
            fill=eye_color, outline=dark_color, width=1, tags='cat'
        )
        # Eye highlight
        canvas.create_oval(
            left_eye_x - 1, eye_y - 1,
            left_eye_x + 2, eye_y + 1,
            fill="#ffffff", outline="", tags='cat'
        )
        
        # Right eye
        canvas.create_oval(
            right_eye_x - eye_width/2, eye_y - eye_height/2,
            right_eye_x + eye_width/2, eye_y + eye_height/2,
            fill=eye_color, outline=dark_color, width=1, tags='cat'
        )
        # Eye highlight
        canvas.create_oval(
            right_eye_x - 1, eye_y - 1,
            right_eye_x + 2, eye_y + 1,
            fill="#ffffff", outline="", tags='cat'
        )
        
        # Draw nose (triangle)
        nose_y = head_y + 5
        nose_size = 4
        canvas.create_polygon(
            head_x, nose_y,
            head_x - nose_size, nose_y + nose_size,
            head_x + nose_size, nose_y + nose_size,
            fill="#ff69b4", outline=dark_color, width=1, tags='cat'
        )
        
        # Draw mouth
        mouth_y = nose_y + nose_size + 2
        canvas.create_line(
            head_x, nose_y + nose_size,
            head_x, mouth_y,
            head_x - 3, mouth_y + 2,
            fill=dark_color, width=1, tags='cat'
        )
        canvas.create_line(
            head_x, mouth_y,
            head_x + 3, mouth_y + 2,
            fill=dark_color, width=1, tags='cat'
        )
        
        # Draw whiskers (swap if facing left)
        whisker_y = nose_y + 1
        whisker_length = 12
        left_whisker_x = head_x - 5 if not is_flipped else head_x + 5
        right_whisker_x = head_x + 5 if not is_flipped else head_x - 5
        left_whisker_end = left_whisker_x - whisker_length if not is_flipped else left_whisker_x + whisker_length
        right_whisker_end = right_whisker_x + whisker_length if not is_flipped else right_whisker_x - whisker_length
        
        # Left whiskers
        canvas.create_line(left_whisker_x, whisker_y, left_whisker_end, whisker_y - 2,
                          fill=dark_color, width=1, tags='cat')
        canvas.create_line(left_whisker_x, whisker_y + 2, left_whisker_end, whisker_y + 2,
                          fill=dark_color, width=1, tags='cat')
        # Right whiskers
        canvas.create_line(right_whisker_x, whisker_y, right_whisker_end, whisker_y - 2,
                          fill=dark_color, width=1, tags='cat')
        canvas.create_line(right_whisker_x, whisker_y + 2, right_whisker_end, whisker_y + 2,
                          fill=dark_color, width=1, tags='cat')
        
        # Draw realistic tail (thicker base, tapers to tip) - swap side if facing left
        tail_base_x = body_x + body_width/2 if not is_flipped else body_x - body_width/2
        tail_base_y = center_y
        tail_length = 30
        tail_base_width = 8
        tail_tip_width = 3
        
        # Tail curve
        tail_angle = math.radians(tail_swing)
        tail_mid_x = tail_base_x + tail_length/2 * math.cos(tail_angle)
        tail_mid_y = tail_base_y + tail_length/2 * math.sin(tail_angle)
        tail_end_x = tail_base_x + tail_length * math.cos(tail_angle)
        tail_end_y = tail_base_y + tail_length * math.sin(tail_angle)
        
        # Draw tail as tapered shape
        perp_angle = tail_angle + math.pi/2
        cos_p = math.cos(perp_angle)
        sin_p = math.sin(perp_angle)
        
        # Base of tail
        base_p1_x = tail_base_x + tail_base_width/2 * cos_p
        base_p1_y = tail_base_y + tail_base_width/2 * sin_p
        base_p2_x = tail_base_x - tail_base_width/2 * cos_p
        base_p2_y = tail_base_y - tail_base_width/2 * sin_p
        
        # Tip of tail
        tip_p1_x = tail_end_x + tail_tip_width/2 * cos_p
        tip_p1_y = tail_end_y + tail_tip_width/2 * sin_p
        tip_p2_x = tail_end_x - tail_tip_width/2 * cos_p
        tip_p2_y = tail_end_y - tail_tip_width/2 * sin_p
        
        # Tail shadow
        canvas.create_polygon(
            base_p1_x + 1, base_p1_y + 1,
            base_p2_x + 1, base_p2_y + 1,
            tip_p2_x + 1, tip_p2_y + 1,
            tip_p1_x + 1, tip_p1_y + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        # Main tail with gradient effect
        canvas.create_polygon(
            base_p1_x, base_p1_y,
            base_p2_x, base_p2_y,
            tip_p2_x, tip_p2_y,
            tip_p1_x, tip_p1_y,
            fill=base_color, outline=dark_color, width=2, smooth=True, tags='cat'
        )
        # Tail highlight
        mid_p1_x = (base_p1_x + tip_p1_x) / 2
        mid_p1_y = (base_p1_y + tip_p1_y) / 2
        mid_p2_x = (base_p2_x + tip_p2_x) / 2
        mid_p2_y = (base_p2_y + tip_p2_y) / 2
        canvas.create_line(
            mid_p1_x, mid_p1_y,
            (tip_p1_x + tip_p2_x) / 2, (tip_p1_y + tip_p2_y) / 2,
            fill=highlight_color, width=1, tags='cat'
        )
        
        # Draw enhanced four paws with shadows and better detail
        paw_size = 6
        paw_y_base = center_y + body_height/2
        
        # Front left paw with shadow (swap if facing left)
        front_left_x = body_x - body_width/3 if not is_flipped else body_x + body_width/3
        front_left_y = paw_y_base - paw_lift[0]
        canvas.create_oval(
            front_left_x - paw_size/2 + 1, front_left_y - paw_size/2 + 1,
            front_left_x + paw_size/2 + 1, front_left_y + paw_size/2 + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        canvas.create_oval(
            front_left_x - paw_size/2, front_left_y - paw_size/2,
            front_left_x + paw_size/2, front_left_y + paw_size/2,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        # Paw pads
        canvas.create_oval(
            front_left_x - 2, front_left_y + 1,
            front_left_x + 2, front_left_y + 3,
            fill="#8b4513", outline="", tags='cat'
        )
        
        # Front right paw with shadow (swap if facing left)
        front_right_x = body_x + body_width/3 if not is_flipped else body_x - body_width/3
        front_right_y = paw_y_base - paw_lift[1]
        canvas.create_oval(
            front_right_x - paw_size/2 + 1, front_right_y - paw_size/2 + 1,
            front_right_x + paw_size/2 + 1, front_right_y + paw_size/2 + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        canvas.create_oval(
            front_right_x - paw_size/2, front_right_y - paw_size/2,
            front_right_x + paw_size/2, front_right_y + paw_size/2,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        # Paw pads
        canvas.create_oval(
            front_right_x - 2, front_right_y + 1,
            front_right_x + 2, front_right_y + 3,
            fill="#8b4513", outline="", tags='cat'
        )
        
        # Back left paw with shadow (use paw_lift[2] if available, else 0) - swap if facing left
        back_left_x = body_x - body_width/4 if not is_flipped else body_x + body_width/4
        back_left_lift = paw_lift[2] if len(paw_lift) > 2 else 0
        back_left_y = paw_y_base + 2 - back_left_lift
        canvas.create_oval(
            back_left_x - paw_size/2 + 1, back_left_y - paw_size/2 + 1,
            back_left_x + paw_size/2 + 1, back_left_y + paw_size/2 + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        canvas.create_oval(
            back_left_x - paw_size/2, back_left_y - paw_size/2,
            back_left_x + paw_size/2, back_left_y + paw_size/2,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        # Paw pads
        canvas.create_oval(
            back_left_x - 2, back_left_y + 1,
            back_left_x + 2, back_left_y + 3,
            fill="#8b4513", outline="", tags='cat'
        )
        
        # Back right paw with shadow (use paw_lift[3] if available, else 0) - swap if facing left
        back_right_x = body_x + body_width/4 if not is_flipped else body_x - body_width/4
        back_right_lift = paw_lift[3] if len(paw_lift) > 3 else 0
        back_right_y = paw_y_base + 2 - back_right_lift
        canvas.create_oval(
            back_right_x - paw_size/2 + 1, back_right_y - paw_size/2 + 1,
            back_right_x + paw_size/2 + 1, back_right_y + paw_size/2 + 1,
            fill=shadow_color, outline="", tags='cat', stipple='gray25'
        )
        canvas.create_oval(
            back_right_x - paw_size/2, back_right_y - paw_size/2,
            back_right_x + paw_size/2, back_right_y + paw_size/2,
            fill=base_color, outline=dark_color, width=2, tags='cat'
        )
        # Paw pads
        canvas.create_oval(
            back_right_x - 2, back_right_y + 1,
            back_right_x + 2, back_right_y + 3,
            fill="#8b4513", outline="", tags='cat'
        )
        
        # Add subtle fur texture lines (suggestion of fur)
        fur_color = "#b0b0b0"
        for i in range(3):
            y_offset = center_y - body_height/4 + i * 3
            canvas.create_line(
                body_x - body_width/3, y_offset,
                body_x + body_width/3, y_offset,
                fill=fur_color, width=1, tags='cat', stipple='gray50'
            )
    
    def close_all(self):
        """Close all clock windows"""
        # Stop audio capture
        if self.audio_available and hasattr(self, 'audio_running'):
            self.audio_running = False
            if hasattr(self, 'audio_thread') and self.audio_thread.is_alive():
                self.audio_thread.join(timeout=1.0)
            if hasattr(self, 'audio'):
                try:
                    self.audio.terminate()
                except:
                    pass
        
        for root in self.root_windows:
            root.destroy()
    
    def update_time(self):
        """Update the clock display on all monitors with smooth animations"""
        now = datetime.now()
        hour = now.hour
        minute = now.minute
        second = now.second
        
        # Format time
        new_time = now.strftime("%I:%M:%S %p")
        new_date = now.strftime("%a %b %d")
        
        # Determine indicator
        if 18 <= hour or hour < 6:
            new_indicator = "🌙"
        else:
            new_indicator = "⭐"
        
        # Get time factor for color interpolation (smooth transition)
        time_factor = get_time_factor(hour, minute + second / 60.0)
        
        # Calculate theme colors (text and glow only, background stays black)
        text_color = interpolate_color(self.night_text, self.day_text, time_factor)
        glow_color = interpolate_color(self.night_glow, self.day_glow, time_factor)
        
        # Update all windows
        for i in range(len(self.root_windows)):
            state = self.animation_states[i]
            canvas = self.canvases[i]
            time_label = self.time_labels[i]
            shadow_labels = self.time_shadow_labels[i]
            date_label = self.date_labels[i]
            indicator_label = self.indicator_labels[i]
            
            # Get window dimensions
            width = self.root_windows[i].winfo_width()
            height = self.root_windows[i].winfo_height()
            
            if width > 1 and height > 1:  # Only draw if window is ready
                # Draw animated background
                self.draw_animated_background(canvas, width, height, i)
            
            # Draw equalizer
            eq_canvas = self.eq_canvases[i]
            eq_width = eq_canvas.winfo_width()
            eq_height = eq_canvas.winfo_height()
            # Use window width if canvas not yet sized
            if eq_width <= 1:
                eq_width = width if width > 1 else 1920
            if eq_height <= 1:
                eq_height = 200
            if eq_width > 1 and eq_height > 1:
                self.draw_equalizer(eq_canvas, eq_width, eq_height, i)
            
            # Draw dancing cat
            cat_canvas = self.cat_canvases[i]
            cat_width = cat_canvas.winfo_width()
            cat_height = cat_canvas.winfo_height()
            if cat_width <= 1:
                cat_width = 200
            if cat_height <= 1:
                cat_height = 120
            if cat_width > 1 and cat_height > 1:
                self.draw_cat(cat_canvas, cat_width, cat_height, i)
            
            # Update text directly (no fade animations)
            time_label.config(text=new_time, fg=text_color)
            date_label.config(text=new_date, fg=text_color)
            indicator_label.config(text=new_indicator, fg=text_color)
            
            # Subtle seconds pulse animation (continuously pulsing with seconds)
            # Pulse from 0.7 to 1.0 based on second progress (smooth sine wave)
            seconds_progress = second + (now.microsecond / 1000000.0)
            pulse = 0.7 + 0.3 * (0.5 + 0.5 * math.sin(seconds_progress * 2 * math.pi))
            state['seconds_pulse'] = pulse
            
            # Update shadow labels with text and apply subtle pulse to glow effect
            for shadow_label, _, _, alpha in shadow_labels:
                shadow_label.config(text=new_time)
                glow_rgb = hex_to_rgb(glow_color)
                # Apply pulse to glow intensity (subtle animation)
                shadow_final = rgb_to_hex((
                    int(glow_rgb[0] * alpha * pulse),
                    int(glow_rgb[1] * alpha * pulse),
                    int(glow_rgb[2] * alpha * pulse)
                ))
                shadow_label.config(fg=shadow_final)
        
        # Update current values
        self.current_time = new_time
        self.current_date = new_date
        self.current_indicator = new_indicator
        
        # Schedule next update (8ms for high refresh rate monitors - ~125 FPS)
        # This works well for both 60Hz and 165Hz monitors
        self.root_windows[0].after(8, self.update_time)


if __name__ == "__main__":
    app = ClockApp()
    if app.root_windows:
        app.root_windows[0].mainloop()

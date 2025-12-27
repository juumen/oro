import tkinter as tk
from tkinter import ttk
import threading
import os
import sys
import time
from pynput import keyboard
import mss
import numpy as np
import pyautogui
from PIL import Image

class MainApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Shabbat Shalom")
        self.root.geometry("300x280")
        self.root.resizable(False, False)
        
        self.is_running = False
        self.main_loop_thread = None
        
        # Region selection
        self.region_window = None
        self.selected_region = None  # (x1, y1, x2, y2)
        self.show_outline = False
        
        # Debug mode - SET TO False FOR PRODUCTION
        self.DEBUG_MODE = True
        self.debug_arrow = None
        
        # Mouse control state
        self.mouse_held = False
        
        # Minigame timing
        self.minigame_start_time = None
        self.minigame_end_time = None
        self.minigame_active = False
        self.end_click_timer = None
        
        # Setup UI
        self.setup_ui()
        
        # Setup global hotkeys
        self.setup_hotkeys()
        
        # Start listening for hotkeys
        self.start_hotkey_listener()
    
    def setup_ui(self):
        """Create the GUI elements"""
        # Frame for buttons
        button_frame = ttk.Frame(self.root, padding="10")
        button_frame.pack(fill=tk.BOTH, expand=True)
        
        # Start/Stop Button (F1)
        self.start_stop_btn = ttk.Button(
            button_frame,
            text="Start/Stop (F1)",
            command=self.toggle_main_loop
        )
        self.start_stop_btn.pack(fill=tk.X, pady=5)
        
        # Change Area Button (F2)
        self.change_area_btn = ttk.Button(
            button_frame,
            text="Change Area (F2)",
            command=self.change_area
        )
        self.change_area_btn.pack(fill=tk.X, pady=5)
        
        # Exit Button (F3)
        self.exit_btn = ttk.Button(
            button_frame,
            text="Exit (F3)",
            command=self.force_exit
        )
        self.exit_btn.pack(fill=tk.X, pady=5)
        
        # Always On Top Checkbox
        self.on_top_var = tk.BooleanVar(value=True)
        self.on_top_checkbox = ttk.Checkbutton(
            button_frame,
            text="Always on Top",
            variable=self.on_top_var,
            command=self.toggle_on_top
        )
        self.on_top_checkbox.pack(fill=tk.X, pady=5)
        
        # Set initial state
        self.root.attributes('-topmost', True)
        
        # Show Outline Checkbox
        self.show_outline_var = tk.BooleanVar(value=True)
        self.show_outline_checkbox = ttk.Checkbutton(
            button_frame,
            text="Show Outline",
            variable=self.show_outline_var,
            command=self.toggle_outline_visibility
        )
        self.show_outline_checkbox.pack(fill=tk.X, pady=5)
        
        # Status label
        self.status_label = ttk.Label(
            button_frame,
            text="Status: Stopped",
            foreground="red"
        )
        self.status_label.pack(fill=tk.X, pady=5)
        
        # Minigame start time label
        self.minigame_start_label = ttk.Label(
            button_frame,
            text="Minigame Start: Not Started",
            foreground="blue"
        )
        self.minigame_start_label.pack(fill=tk.X, pady=2)
        
        # Minigame end time label
        self.minigame_end_label = ttk.Label(
            button_frame,
            text="Minigame End: Not Ended",
            foreground="purple"
        )
        self.minigame_end_label.pack(fill=tk.X, pady=2)
    
    def setup_hotkeys(self):
        """Define hotkey callbacks"""
        self.hotkeys = {
            keyboard.Key.f1: self.toggle_main_loop,
            keyboard.Key.f2: self.change_area,
            keyboard.Key.f3: self.force_exit,
        }
    
    def start_hotkey_listener(self):
        """Start listening for global hotkeys in a separate thread"""
        def listen():
            with keyboard.Listener(on_press=self.on_key_press) as listener:
                listener.join()
        
        listener_thread = threading.Thread(target=listen, daemon=True)
        listener_thread.start()
    
    def on_key_press(self, key):
        """Handle global key press events"""
        if key in self.hotkeys:
            self.hotkeys[key]()
    
    def toggle_main_loop(self):
        """Toggle the main loop on/off"""
        self.is_running = not self.is_running
        
        if self.is_running:
            self.status_label.config(text="Status: Running", foreground="green")
            self.start_stop_btn.config(text="Stop (F1)")
            # Start the main loop in a separate thread
            self.main_loop_thread = threading.Thread(target=self.main_loop, daemon=True)
            self.main_loop_thread.start()
        else:
            self.status_label.config(text="Status: Stopped", foreground="red")
            self.start_stop_btn.config(text="Start (F1)")
            # Cancel any pending autoclick timer when stopping
            if self.end_click_timer:
                self.end_click_timer.cancel()
                self.end_click_timer = None
    
    def main_loop(self):
        """Main loop that runs when started"""
        while self.is_running:
            try:
                self.fishing()
            except Exception as e:
                print(f"Error in fishing: {e}")
    
    def fishing(self):
        """Stage 3: Fishing - Catch the fish"""
        self.update_status("Stage: Fishing")
        
        # Take screenshot and check for blue color
        if self.selected_region:
            x1, y1, x2, y2 = self.selected_region
            
            with mss.mss() as sct:
                # Target blue color (85, 170, 255) - RGB format
                target_blue = (85, 170, 255)
                
                # Define the monitor region
                monitor = {"top": y1, "left": x1, "width": x2 - x1, "height": y2 - y1}
                
                # Capture the screen
                screenshot = sct.grab(monitor)
                
                # Convert to numpy array (BGR format)
                img = np.array(screenshot)
                
                # Check if the color exists in the image
                # Note: mss returns BGRA, so we need to check in BGR format
                # RGB (85, 170, 255) = BGR (255, 170, 85)
                blue_mask = (
                    (img[:, :, 2] == target_blue[0]) & 
                    (img[:, :, 1] == target_blue[1]) & 
                    (img[:, :, 0] == target_blue[2])
                )
                
                # Check if target_blue is found
                if np.any(blue_mask):
                    # Track minigame start
                    if not self.minigame_active:
                        self.minigame_active = True
                        self.minigame_start_time = time.strftime("%H:%M:%S")
                        self.update_minigame_start(self.minigame_start_time)
                        # Cancel any pending autoclick timer from previous minigame
                        if self.end_click_timer:
                            self.end_click_timer.cancel()
                            self.end_click_timer = None
                    
                    # Find all blue pixel positions
                    blue_coords = np.where(blue_mask)
                    
                    # Calculate center x position of the blue area
                    center_x = int(np.mean(blue_coords[1]))  # Horizontal center
                    
                    # Convert to screen coordinates - place at top of mss region
                    screen_x = x1 + center_x
                    screen_y = y1  # Top of the mss region
                    
                    # Show arrow at the top of mss, centered on blue x-axis
                    self.debug_point_arrow(screen_x, screen_y, color='red', size=20)
                    
                    # Find black pixels (25, 25, 25) above and below the blue region
                    # Get vertical slice at the middle X coordinate
                    middle_x = center_x
                    vertical_slice = img[:, middle_x, :]
                    
                    # Get blue Y positions in the middle X slice
                    blue_y_in_slice = blue_coords[0][blue_coords[1] == middle_x]
                    
                    if len(blue_y_in_slice) > 0:
                        min_blue_y = np.min(blue_y_in_slice)
                        max_blue_y = np.max(blue_y_in_slice)
                        
                        # Find black color (25, 25, 25)
                        target_black = (25, 25, 25)
                        black_mask = (
                            (vertical_slice[:, 2] == target_black[0]) &
                            (vertical_slice[:, 1] == target_black[1]) &
                            (vertical_slice[:, 0] == target_black[2])
                        )
                        
                        # Search for black only ABOVE and BELOW the blue region
                        top_black_y = None
                        bottom_black_y = None
                        
                        # Search above blue for the closest black to blue
                        if min_blue_y > 0:
                            black_above = np.where(black_mask[:min_blue_y])[0]
                            if len(black_above) > 0:
                                top_black_y = black_above[-1]  # Closest to blue
                        
                        # Search below blue for the last black pixel
                        if max_blue_y < len(vertical_slice) - 1:
                            black_below = np.where(black_mask[max_blue_y+1:])[0]
                            if len(black_below) > 0:
                                bottom_black_y = max_blue_y + 1 + black_below[-1]  # Last black pixel
                        
                        # Show arrows at top and bottom black pixels (only once)
                        if not hasattr(self, 'debug_arrows_horizontal') or len(self.debug_arrows_horizontal) == 0:
                            if top_black_y is not None:
                                top_absolute_y = y1 + top_black_y
                                arrow_x = x1 - 20  # 20 pixels to the left of the region
                                self.debug_point_arrow_horizontal(arrow_x, top_absolute_y, 'red', 20)
                            
                            if bottom_black_y is not None:
                                bottom_absolute_y = y1 + bottom_black_y
                                arrow_x = x1 - 20  # 20 pixels to the left of the region
                                self.debug_point_arrow_horizontal(arrow_x, bottom_absolute_y, 'yellow', 20)
                        
                        # Process the region between top and bottom black
                        if top_black_y is not None and bottom_black_y is not None:
                            # Crop the vertical slice to only the region between top and bottom black
                            cropped_slice = vertical_slice[top_black_y:bottom_black_y+1, :]
                            
                            # Search for white color (255, 255, 255) in the cropped slice
                            target_white = (255, 255, 255)
                            white_mask = (
                                (cropped_slice[:, 2] == target_white[0]) &
                                (cropped_slice[:, 1] == target_white[1]) &
                                (cropped_slice[:, 0] == target_white[2])
                            )
                            
                            if np.any(white_mask):
                                white_indices = np.where(white_mask)[0]
                                top_white_local = white_indices[0]  # First white in cropped slice
                                bottom_white_local = white_indices[-1]  # Last white in cropped slice
                                
                                # Calculate height of white region
                                white_height = bottom_white_local - top_white_local + 1
                                
                                # Convert to absolute screen coordinates
                                top_white_absolute_y = y1 + top_black_y + top_white_local
                                bottom_white_absolute_y = y1 + top_black_y + bottom_white_local
                                middle_white_absolute_y = (top_white_absolute_y + bottom_white_absolute_y) // 2
                                
                                # Find black pixels in the cropped slice and group them
                                black_in_crop_mask = (
                                    (cropped_slice[:, 2] == target_black[0]) &
                                    (cropped_slice[:, 1] == target_black[1]) &
                                    (cropped_slice[:, 0] == target_black[2])
                                )
                                
                                if np.any(black_in_crop_mask):
                                    black_positions = np.where(black_in_crop_mask)[0]
                                    
                                    # Group black pixels with gap tolerance
                                    gap_tolerance = white_height * 2
                                    groups = []
                                    current_group = [black_positions[0]]
                                    
                                    for i in range(1, len(black_positions)):
                                        gap = black_positions[i] - black_positions[i-1]
                                        if gap <= gap_tolerance + 1:  # +1 because consecutive pixels have gap of 1
                                            current_group.append(black_positions[i])
                                        else:
                                            groups.append(current_group)
                                            current_group = [black_positions[i]]
                                    groups.append(current_group)
                                    
                                    # Find the biggest group
                                    biggest_group = max(groups, key=len)
                                    group_top = biggest_group[0]
                                    group_bottom = biggest_group[-1]
                                    
                                    # Convert to absolute screen coordinates
                                    group_top_absolute_y = y1 + top_black_y + group_top
                                    group_bottom_absolute_y = y1 + top_black_y + group_bottom
                                    
                                    # Show arrow at middle of white pixel
                                    arrow_x_white = x2 + 20  # 20 pixels to the right of the region
                                    self.debug_point_arrow_left(arrow_x_white, middle_white_absolute_y, 'cyan', 20)
                                    
                                    # Show arrow at middle of user-controlled region (black cluster)
                                    group_middle_absolute_y = (group_top_absolute_y + group_bottom_absolute_y) // 2
                                    arrow_x_cluster = x2 + 20  # 20 pixels to the right of the region
                                    self.debug_point_arrow_left_black(arrow_x_cluster, group_middle_absolute_y, 'magenta', 20)
                                    
                                    # Control logic: Track white pixel with black group
                                    # If black group is below white pixel → hold mouse to move up
                                    # If black group is above white pixel → release mouse to fall down
                                    if group_middle_absolute_y > middle_white_absolute_y:
                                        # Black group below target - hold mouse to move up
                                        if not self.mouse_held:
                                            pyautogui.mouseDown()
                                            self.mouse_held = True
                                    else:
                                        # Black group above target - release mouse to fall
                                        if self.mouse_held:
                                            pyautogui.mouseUp()
                                            self.mouse_held = False
                else:
                    # Track minigame end
                    if self.minigame_active:
                        self.minigame_active = False
                        self.minigame_end_time = time.strftime("%H:%M:%S")
                        self.update_minigame_end(self.minigame_end_time)
                        # Schedule mouse click 5 seconds after minigame end
                        self.end_click_timer = threading.Timer(5.0, self.delayed_click)
                        self.end_click_timer.start()
                    
                    # Blue not found, destroy the arrows
                    if self.debug_arrow:
                        try:
                            self.debug_arrow.destroy()
                            self.debug_arrow = None
                        except:
                            pass
                    
                    # Destroy horizontal arrows if they exist
                    if hasattr(self, 'debug_arrows_horizontal'):
                        for arrow in self.debug_arrows_horizontal.values():
                            try:
                                arrow.destroy()
                            except:
                                pass
                        self.debug_arrows_horizontal = {}
                    
                    # Destroy white pixel arrow
                    if hasattr(self, 'debug_arrow_left'):
                        if self.debug_arrow_left:
                            try:
                                self.debug_arrow_left.destroy()
                                self.debug_arrow_left = None
                                self.debug_arrow_left_last_pos = None
                            except:
                                pass
                    
                    # Release mouse when minigame ends
                    if self.mouse_held:
                        pyautogui.mouseUp()
                        self.mouse_held = False
                    
                    # Destroy black cluster middle arrow
                    if hasattr(self, 'debug_arrow_left_black'):
                        if self.debug_arrow_left_black:
                            try:
                                self.debug_arrow_left_black.destroy()
                                self.debug_arrow_left_black = None
                                self.debug_arrow_left_black_last_pos = None
                            except:
                                pass
                
    
    def update_status(self, message):
        """Update the status label safely from any thread"""
        try:
            self.root.after(0, lambda: self.status_label.config(text=message))
        except:
            pass
    
    def update_minigame_start(self, start_time):
        """Update the minigame start time label safely from any thread"""
        try:
            self.root.after(0, lambda: self.minigame_start_label.config(text=f"Minigame Start: {start_time}"))
        except:
            pass
    
    def update_minigame_end(self, end_time):
        """Update the minigame end time label safely from any thread"""
        try:
            self.root.after(0, lambda: self.minigame_end_label.config(text=f"Minigame End: {end_time}"))
        except:
            pass
    
    def delayed_click(self):
        """Perform a mouse click 5 seconds after minigame end"""
        try:
            pyautogui.click()
            print(f"Auto-click executed at {time.strftime('%H:%M:%S')}")
        except Exception as e:
            print(f"Error performing auto-click: {e}")
        # ========== DEBUG FUNCTIONS - EASY TO REMOVE ==========
    def debug_point_arrow(self, x, y, color='red', size=20):
        """Show a debug arrow pointing DOWN at coordinates (x, y)
        To remove all debug arrows: Set self.DEBUG_MODE = False at top of __init__
        """
        if not self.DEBUG_MODE:
            return
        
        # If arrow exists, just move it
        if self.debug_arrow:
            try:
                self.debug_arrow.geometry(f"{size}x{size}+{x-size//2}+{y-size//2}")
                return
            except:
                self.debug_arrow = None
        
        # Create a small window with an arrow/triangle
        self.debug_arrow = tk.Toplevel(self.root)
        self.debug_arrow.withdraw()  # Hide initially to prevent flash
        self.debug_arrow.overrideredirect(True)
        self.debug_arrow.transient(self.root)  # Prevent taskbar flash
        self.debug_arrow.geometry(f"{size}x{size}+{x-size//2}+{y-size//2}")
        self.debug_arrow.attributes('-topmost', True)
        self.debug_arrow.attributes('-transparentcolor', 'black')
        
        canvas = tk.Canvas(
            self.debug_arrow,
            width=size,
            height=size,
            bg='black',
            highlightthickness=0
        )
        canvas.pack()
        
        # Draw downward-pointing triangle
        center = size // 2
        canvas.create_polygon(
            center, size - 3,           # Bottom point
            3, 3,                        # Top left
            size - 3, 3,                 # Top right
            fill=color,
            outline=color,
            width=2
        )
        
        # Update and show without taking focus
        self.debug_arrow.update_idletasks()
        self.debug_arrow.deiconify()
    
    def debug_point_arrow_horizontal(self, x, y, color='red', size=20):
        """Show a debug arrow pointing RIGHT at coordinates (x, y)
        To remove all debug arrows: Set self.DEBUG_MODE = False at top of __init__
        """
        if not self.DEBUG_MODE:
            return
        
        # Store horizontal arrows separately to allow multiple
        if not hasattr(self, 'debug_arrows_horizontal'):
            self.debug_arrows_horizontal = {}
        
        arrow_key = f"{color}_{y}"
        
        # If this arrow exists, don't recreate it
        if arrow_key in self.debug_arrows_horizontal:
            return
        
        # Create a small window with a right-pointing triangle
        arrow_window = tk.Toplevel(self.root)
        arrow_window.withdraw()
        arrow_window.overrideredirect(True)
        arrow_window.transient(self.root)  # Prevent taskbar flash
        arrow_window.geometry(f"{size}x{size}+{x}+{y-size//2}")
        arrow_window.attributes('-topmost', True)
        arrow_window.attributes('-transparentcolor', 'black')
        
        canvas = tk.Canvas(
            arrow_window,
            width=size,
            height=size,
            bg='black',
            highlightthickness=0
        )
        canvas.pack()
        
        # Draw right-pointing triangle
        center = size // 2
        canvas.create_polygon(
            size - 3, center,           # Right point
            3, 3,                        # Top left
            3, size - 3,                 # Bottom left
            fill=color,
            outline=color,
            width=2
        )
        
        self.debug_arrows_horizontal[arrow_key] = arrow_window
        
        # Defer showing to avoid flash - only show after both arrows are ready
        arrow_window.after(1, lambda: arrow_window.deiconify())
    
    def debug_point_arrow_left(self, x, y, color='red', size=20):
        """Show a debug arrow pointing LEFT at coordinates (x, y)
        To remove all debug arrows: Set self.DEBUG_MODE = False at top of __init__
        """
        if not self.DEBUG_MODE:
            return
        
        # Store left arrows separately
        if not hasattr(self, 'debug_arrow_left'):
            self.debug_arrow_left = None
        
        # Store last position to check if it changed
        if not hasattr(self, 'debug_arrow_left_last_pos'):
            self.debug_arrow_left_last_pos = None
        
        # If arrow exists and position changed, move it
        if self.debug_arrow_left:
            if self.debug_arrow_left_last_pos != (x, y):
                try:
                    self.debug_arrow_left.geometry(f"{size}x{size}+{x}+{y-size//2}")
                    self.debug_arrow_left_last_pos = (x, y)
                except:
                    self.debug_arrow_left = None
                    self.debug_arrow_left_last_pos = None
            return
        
        # Create a small window with a left-pointing triangle
        arrow_window = tk.Toplevel(self.root)
        arrow_window.withdraw()
        arrow_window.overrideredirect(True)
        arrow_window.transient(self.root)  # Prevent taskbar flash
        arrow_window.geometry(f"{size}x{size}+{x}+{y-size//2}")
        arrow_window.attributes('-topmost', True)
        arrow_window.attributes('-transparentcolor', 'black')
        
        canvas = tk.Canvas(
            arrow_window,
            width=size,
            height=size,
            bg='black',
            highlightthickness=0
        )
        canvas.pack()
        
        # Draw left-pointing triangle
        center = size // 2
        canvas.create_polygon(
            3, center,                   # Left point
            size - 3, 3,                 # Top right
            size - 3, size - 3,          # Bottom right
            fill=color,
            outline=color,
            width=2
        )
        
        # Update and show
        arrow_window.update_idletasks()
        arrow_window.deiconify()
        
        self.debug_arrow_left = arrow_window
        self.debug_arrow_left_last_pos = (x, y)
    
    def debug_point_arrow_left_black(self, x, y, color='magenta', size=20):
        """Show a debug arrow pointing LEFT at black group coordinates (x, y)
        To remove all debug arrows: Set self.DEBUG_MODE = False at top of __init__
        """
        if not self.DEBUG_MODE:
            return
        
        # Store black group arrow separately
        if not hasattr(self, 'debug_arrow_left_black'):
            self.debug_arrow_left_black = None
        
        # Store last position to check if it changed
        if not hasattr(self, 'debug_arrow_left_black_last_pos'):
            self.debug_arrow_left_black_last_pos = None
        
        # If arrow exists and position changed, move it
        if self.debug_arrow_left_black:
            if self.debug_arrow_left_black_last_pos != (x, y):
                try:
                    self.debug_arrow_left_black.geometry(f"{size}x{size}+{x}+{y-size//2}")
                    self.debug_arrow_left_black_last_pos = (x, y)
                except:
                    self.debug_arrow_left_black = None
                    self.debug_arrow_left_black_last_pos = None
            return
        
        # Create a small window with a left-pointing triangle
        arrow_window = tk.Toplevel(self.root)
        arrow_window.withdraw()
        arrow_window.overrideredirect(True)
        arrow_window.transient(self.root)  # Prevent taskbar flash
        arrow_window.geometry(f"{size}x{size}+{x}+{y-size//2}")
        arrow_window.attributes('-topmost', True)
        arrow_window.attributes('-transparentcolor', 'black')
        
        canvas = tk.Canvas(
            arrow_window,
            width=size,
            height=size,
            bg='black',
            highlightthickness=0
        )
        canvas.pack()
        
        # Draw left-pointing triangle
        center = size // 2
        canvas.create_polygon(
            3, center,                   # Left point
            size - 3, 3,                 # Top right
            size - 3, size - 3,          # Bottom right
            fill=color,
            outline=color,
            width=2
        )
        
        # Update and show
        arrow_window.update_idletasks()
        arrow_window.deiconify()
        
        self.debug_arrow_left_black = arrow_window
        self.debug_arrow_left_black_last_pos = (x, y)
    
    def debug_point_arrow_left_cluster_top(self, x, y, color='magenta', size=20):
        """Show a debug arrow pointing LEFT at top of user-controlled cluster
        To remove all debug arrows: Set self.DEBUG_MODE = False at top of __init__
        """
        if not self.DEBUG_MODE:
            return
        
        # Store cluster top arrow separately
        if not hasattr(self, 'debug_arrow_cluster_top'):
            self.debug_arrow_cluster_top = None
        
        # Store last position to check if it changed
        if not hasattr(self, 'debug_arrow_cluster_top_last_pos'):
            self.debug_arrow_cluster_top_last_pos = None
        
        # If arrow exists and position changed, move it
        if self.debug_arrow_cluster_top:
            if self.debug_arrow_cluster_top_last_pos != (x, y):
                try:
                    self.debug_arrow_cluster_top.geometry(f"{size}x{size}+{x}+{y-size//2}")
                    self.debug_arrow_cluster_top_last_pos = (x, y)
                except:
                    self.debug_arrow_cluster_top = None
                    self.debug_arrow_cluster_top_last_pos = None
            return
        
        # Create a small window with a left-pointing triangle
        arrow_window = tk.Toplevel(self.root)
        arrow_window.withdraw()
        arrow_window.overrideredirect(True)
        arrow_window.transient(self.root)
        arrow_window.geometry(f"{size}x{size}+{x}+{y-size//2}")
        arrow_window.attributes('-topmost', True)
        arrow_window.attributes('-transparentcolor', 'black')
        
        canvas = tk.Canvas(
            arrow_window,
            width=size,
            height=size,
            bg='black',
            highlightthickness=0
        )
        canvas.pack()
        
        # Draw left-pointing triangle
        center = size // 2
        canvas.create_polygon(
            3, center,
            size - 3, 3,
            size - 3, size - 3,
            fill=color,
            outline=color,
            width=2
        )
        
        arrow_window.update_idletasks()
        arrow_window.deiconify()
        
        self.debug_arrow_cluster_top = arrow_window
        self.debug_arrow_cluster_top_last_pos = (x, y)
    
    def debug_point_arrow_left_cluster_bottom(self, x, y, color='orange', size=20):
        """Show a debug arrow pointing LEFT at bottom of user-controlled cluster
        To remove all debug arrows: Set self.DEBUG_MODE = False at top of __init__
        """
        if not self.DEBUG_MODE:
            return
        
        # Store cluster bottom arrow separately
        if not hasattr(self, 'debug_arrow_cluster_bottom'):
            self.debug_arrow_cluster_bottom = None
        
        # Store last position to check if it changed
        if not hasattr(self, 'debug_arrow_cluster_bottom_last_pos'):
            self.debug_arrow_cluster_bottom_last_pos = None
        
        # If arrow exists and position changed, move it
        if self.debug_arrow_cluster_bottom:
            if self.debug_arrow_cluster_bottom_last_pos != (x, y):
                try:
                    self.debug_arrow_cluster_bottom.geometry(f"{size}x{size}+{x}+{y-size//2}")
                    self.debug_arrow_cluster_bottom_last_pos = (x, y)
                except:
                    self.debug_arrow_cluster_bottom = None
                    self.debug_arrow_cluster_bottom_last_pos = None
            return
        
        # Create a small window with a left-pointing triangle
        arrow_window = tk.Toplevel(self.root)
        arrow_window.withdraw()
        arrow_window.overrideredirect(True)
        arrow_window.transient(self.root)
        arrow_window.geometry(f"{size}x{size}+{x}+{y-size//2}")
        arrow_window.attributes('-topmost', True)
        arrow_window.attributes('-transparentcolor', 'black')
        
        canvas = tk.Canvas(
            arrow_window,
            width=size,
            height=size,
            bg='black',
            highlightthickness=0
        )
        canvas.pack()
        
        # Draw left-pointing triangle
        center = size // 2
        canvas.create_polygon(
            3, center,
            size - 3, 3,
            size - 3, size - 3,
            fill=color,
            outline=color,
            width=2
        )
        
        arrow_window.update_idletasks()
        arrow_window.deiconify()
        
        self.debug_arrow_cluster_bottom = arrow_window
        self.debug_arrow_cluster_bottom_last_pos = (x, y)
    
    def debug_clear_arrow(self):
        """Clear the debug arrow"""
        # Clear main arrow (green)
        if self.DEBUG_MODE and self.debug_arrow:
            try:
                self.debug_arrow.destroy()
            except:
                pass
            self.debug_arrow = None
            
            # Only clear horizontal arrows when green arrow is cleared
            if hasattr(self, 'debug_arrows_horizontal'):
                for arrow in self.debug_arrows_horizontal.values():
                    try:
                        arrow.destroy()
                    except:
                        pass
                self.debug_arrows_horizontal = {}
        
        # Clear left arrow (white)
        if hasattr(self, 'debug_arrow_left') and self.debug_arrow_left:
            try:
                self.debug_arrow_left.destroy()
            except:
                pass
            self.debug_arrow_left = None
        
        # Clear left arrow (black group)
        if hasattr(self, 'debug_arrow_left_black') and self.debug_arrow_left_black:
            try:
                self.debug_arrow_left_black.destroy()
            except:
                pass
            self.debug_arrow_left_black = None
    # ========== END DEBUG FUNCTIONS ==========
    
    def change_area(self):
        """Allow user to select a screen area"""
        # Close existing region window if any
        if self.region_window:
            self.region_window.destroy()
        
        # Create selection window
        self.start_region_selection()
    
    def start_region_selection(self):
        """Start the region selection process"""
        # Create a fullscreen transparent window for selection
        selection_window = tk.Toplevel(self.root)
        selection_window.attributes('-fullscreen', True)
        selection_window.attributes('-alpha', 0.3)
        selection_window.attributes('-topmost', True)
        selection_window.configure(bg='black')
        
        canvas = tk.Canvas(selection_window, cursor="cross", bg='black', highlightthickness=0)
        canvas.pack(fill=tk.BOTH, expand=True)
        
        # Variables for tracking selection
        start_x = None
        start_y = None
        rect = None
        
        def on_mouse_down(event):
            nonlocal start_x, start_y
            start_x = event.x
            start_y = event.y
        
        def on_mouse_drag(event):
            nonlocal rect
            if start_x is not None and start_y is not None:
                # Delete previous rectangle
                if rect:
                    canvas.delete(rect)
                # Draw new rectangle
                rect = canvas.create_rectangle(
                    start_x, start_y, event.x, event.y,
                    outline='red', width=3
                )
        
        def on_mouse_up(event):
            nonlocal start_x, start_y
            if start_x is not None and start_y is not None:
                # Calculate absolute screen coordinates
                x1 = min(start_x, event.x)
                y1 = min(start_y, event.y)
                x2 = max(start_x, event.x)
                y2 = max(start_y, event.y)
                
                # Store the selected region
                self.selected_region = (x1, y1, x2, y2)
                
                # Close selection window
                selection_window.destroy()
                
                # Create persistent overlay showing the selected region if enabled
                if self.show_outline_var.get():
                    self.create_region_overlay()
        
        # Bind mouse events
        canvas.bind('<Button-1>', on_mouse_down)
        canvas.bind('<B1-Motion>', on_mouse_drag)
        canvas.bind('<ButtonRelease-1>', on_mouse_up)
        
        # ESC to cancel
        selection_window.bind('<Escape>', lambda e: selection_window.destroy())
    
    def create_region_overlay(self):
        """Create a persistent overlay showing the selected region"""
        if not self.selected_region:
            return
        
        x1, y1, x2, y2 = self.selected_region
        width = x2 - x1
        height = y2 - y1
        
        # Create overlay window
        self.region_window = tk.Toplevel(self.root)
        self.region_window.overrideredirect(True)
        self.region_window.attributes('-topmost', True)
        self.region_window.attributes('-transparentcolor', 'gray15')
        self.region_window.geometry(f"{width}x{height}+{x1}+{y1}")
        
        # Force window to stay on top
        self.region_window.wm_attributes('-topmost', 1)
        
        # Create canvas for drawing the outline
        canvas = tk.Canvas(
            self.region_window,
            width=width,
            height=height,
            bg='gray15',
            highlightthickness=0,
            cursor='fleur'
        )
        canvas.pack()
        
        # Draw white outline
        canvas.create_rectangle(
            0, 0, width, height,
            outline='white',
            width=2
        )
        
        # Update window to ensure it's drawn
        self.region_window.update()
        
        # Make window draggable
        drag_data = {'x': 0, 'y': 0}
        
        def on_drag_start(event):
            drag_data['x'] = event.x
            drag_data['y'] = event.y
        
        def on_drag_motion(event):
            x = self.region_window.winfo_x() + event.x - drag_data['x']
            y = self.region_window.winfo_y() + event.y - drag_data['y']
            self.region_window.geometry(f"+{x}+{y}")
            # Update stored region coordinates
            self.selected_region = (x, y, x + width, y + height)
        
        canvas.bind('<Button-1>', on_drag_start)
        canvas.bind('<B1-Motion>', on_drag_motion)
    
    def toggle_on_top(self):
        """Toggle always on top"""
        self.root.attributes('-topmost', self.on_top_var.get())
    
    def toggle_outline_visibility(self):
        """Toggle the outline visibility"""
        if self.show_outline_var.get():
            # Show the outline if a region is selected
            if self.selected_region and not self.region_window:
                self.create_region_overlay()
        else:
            # Hide the outline
            if self.region_window:
                self.region_window.destroy()
                self.region_window = None
    
    def force_exit(self):
        """Force close the application"""
        os._exit(0)

def main():
    root = tk.Tk()
    app = MainApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()

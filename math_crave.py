import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog
from PIL import Image, ImageTk, ImageGrab
import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
import io
import os

class GraphExtractorApp:
    def __init__(self, master):
        self.master = master
        master.title("Graph Formula Extractor")
        master.geometry("1200x800") # Adjust window size as needed

        self.image_path = None
        self.original_image = None
        self.display_image = None
        self.photo_image = None
        self.points_data = {'x': [], 'y': []} # To store (x, y) coordinates of the curve
        self.pixel_points = [] # To store (px, py) coordinates clicked on canvas

        # Variables for image coordinates mapping
        self.image_coords_start = None # (px, py) of user-defined graph origin in image
        self.image_coords_end = None   # (px, py) of user-defined graph end in image (e.g., top-right)
        self.real_coords_start = None  # (real_x, real_y) for image_coords_start
        self.real_coords_end = None    # (real_x, real_y) for image_coords_end

        # --- UI Elements ---
        self.frame_controls = tk.Frame(master, padx=10, pady=10, bd=2, relief="groove")
        self.frame_controls.pack(side=tk.LEFT, fill=tk.Y)

        self.btn_load_image = tk.Button(self.frame_controls, text="Load Image", command=self.load_image)
        self.btn_load_image.pack(pady=5, fill=tk.X)

        self.btn_define_axes = tk.Button(self.frame_controls, text="Define Graph Bounds (2 clicks)", command=self.start_define_axes)
        self.btn_define_axes.pack(pady=5, fill=tk.X)

        self.btn_add_point = tk.Button(self.frame_controls, text="Add Curve Point (Click on curve)", command=self.start_add_point)
        self.btn_add_point.pack(pady=5, fill=tk.X)

        self.btn_clear_points = tk.Button(self.frame_controls, text="Clear Points", command=self.clear_points)
        self.btn_clear_points.pack(pady=5, fill=tk.X)

        self.btn_extract_formula = tk.Button(self.frame_controls, text="Extract Formula", command=self.extract_formula)
        self.btn_extract_formula.pack(pady=10, fill=tk.X)

        self.btn_show_fit_plot = tk.Button(self.frame_controls, text="Show Fit Plot", command=self.show_fit_plot)
        self.btn_show_fit_plot.pack(pady=5, fill=tk.X)

        self.label_instructions = tk.Label(self.frame_controls, text="Instructions:\n1. Load Image\n2. Define Graph Bounds (e.g., (0,0) and (max_x, max_y))\n3. Add Curve Points\n4. Extract Formula", justify=tk.LEFT)
        self.label_instructions.pack(pady=10, fill=tk.X)

        self.label_formula = tk.Label(self.frame_controls, text="Extracted Formula:\n", wraplength=200, justify=tk.LEFT)
        self.label_formula.pack(pady=10, fill=tk.X)

        # Canvas for displaying image and marking points
        self.canvas = tk.Canvas(master, bg="grey", bd=2, relief="sunken")
        self.canvas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        self.current_mode = None # 'define_axes_1', 'define_axes_2', 'add_point'

    def load_image(self):
        self.image_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.gif *.bmp")]
        )
        if self.image_path:
            self.original_image = Image.open(self.image_path)
            self.display_image_on_canvas()
            self.clear_points()
            messagebox.showinfo("Image Loaded", "Image loaded successfully. Now define graph bounds.")

    def display_image_on_canvas(self):
        if self.original_image:
            # Resize image to fit canvas while maintaining aspect ratio
            canvas_width = self.canvas.winfo_width() if self.canvas.winfo_width() > 1 else 800
            canvas_height = self.canvas.winfo_height() if self.canvas.winfo_height() > 1 else 600

            img_width, img_height = self.original_image.size
            aspect_ratio = img_width / img_height

            if img_width > canvas_width or img_height > canvas_height:
                if (canvas_width / aspect_ratio) <= canvas_height:
                    new_width = canvas_width
                    new_height = int(canvas_width / aspect_ratio)
                else:
                    new_height = canvas_height
                    new_width = int(canvas_height * aspect_ratio)
            else:
                new_width, new_height = img_width, img_height

            self.display_image = self.original_image.resize((new_width, new_height), Image.LANCZOS)
            self.photo_image = ImageTk.PhotoImage(self.display_image)

            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)
            self.canvas.config(scrollregion=self.canvas.bbox(tk.ALL))
            self.draw_points_on_canvas()

    def start_define_axes(self):
        if not self.original_image:
            messagebox.showerror("Error", "Please load an image first.")
            return
        self.current_mode = 'define_axes_1'
        self.image_coords_start = None
        self.image_coords_end = None
        self.real_coords_start = None
        self.real_coords_end = None
        self.clear_points() # Clear any old points
        messagebox.showinfo("Instructions", "Click on the origin (e.g., (0,0)) of your graph.")

    def start_add_point(self):
        if not self.original_image:
            messagebox.showerror("Error", "Please load an image first.")
            return
        if not self.image_coords_start or not self.image_coords_end:
            messagebox.showerror("Error", "Please define graph bounds first.")
            return
        self.current_mode = 'add_point'
        messagebox.showinfo("Instructions", "Click on points along the curve. Click 'Clear Points' or change mode to stop.")

    def clear_points(self):
        self.points_data = {'x': [], 'y': []}
        self.pixel_points = []
        self.canvas.delete("all")
        self.display_image_on_canvas() # Redraw image without points
        self.label_formula.config(text="Extracted Formula:\n")

    def on_canvas_click(self, event):
        px, py = event.x, event.y
        if not self.display_image:
            return

        if self.current_mode == 'define_axes_1':
            self.image_coords_start = (px, py)
            try:
                real_x = float(simpledialog.askstring("Input", "Enter REAL X-coordinate for this point:", parent=self.master))
                real_y = float(simpledialog.askstring("Input", "Enter REAL Y-coordinate for this point:", parent=self.master))
                self.real_coords_start = (real_x, real_y)
                messagebox.showinfo("Instructions", "Now click on the end point (e.g., top-right) of your graph region.")
                self.current_mode = 'define_axes_2'
            except (ValueError, TypeError):
                messagebox.showerror("Error", "Invalid input for real coordinates. Please try again.")
                self.image_coords_start = None
                self.real_coords_start = None
                self.current_mode = None # Reset mode
            self.draw_points_on_canvas()

        elif self.current_mode == 'define_axes_2':
            self.image_coords_end = (px, py)
            try:
                real_x = float(simpledialog.askstring("Input", "Enter REAL X-coordinate for this point:", parent=self.master))
                real_y = float(simpledialog.askstring("Input", "Enter REAL Y-coordinate for this point:", parent=self.master))
                self.real_coords_end = (real_x, real_y)
                messagebox.showinfo("Success", "Graph bounds defined. You can now add curve points.")
                self.current_mode = None # Reset mode, user can now click 'Add Curve Point'
            except (ValueError, TypeError):
                messagebox.showerror("Error", "Invalid input for real coordinates. Please try again.")
                self.image_coords_end = None
                self.real_coords_end = None
                self.current_mode = 'define_axes_1' # Go back to start defining axes
            self.draw_points_on_canvas()

        elif self.current_mode == 'add_point':
            if self.image_coords_start and self.image_coords_end and self.real_coords_start and self.real_coords_end:
                real_x, real_y = self.pixel_to_real_coords(px, py)
                if real_x is not None and real_y is not None:
                    self.points_data['x'].append(real_x)
                    self.points_data['y'].append(real_y)
                    self.pixel_points.append((px, py))
                    self.draw_points_on_canvas()
                    messagebox.showinfo("Point Added", f"Added point: ({real_x:.2f}, {real_y:.2f})", icon='info')
            else:
                messagebox.showerror("Error", "Please define graph bounds first before adding curve points.")
                self.current_mode = None # Exit add point mode
        else:
            # If not in any specific mode, just redraw
            self.draw_points_on_canvas()


    def draw_points_on_canvas(self):
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo_image)

        # Draw axis definition points
        if self.image_coords_start:
            self.canvas.create_oval(self.image_coords_start[0]-5, self.image_coords_start[1]-5,
                                    self.image_coords_start[0]+5, self.image_coords_start[1]+5,
                                    fill="red", outline="red")
            if self.real_coords_start:
                self.canvas.create_text(self.image_coords_start[0]+15, self.image_coords_start[1]-10,
                                        text=f"({self.real_coords_start[0]:.1f},{self.real_coords_start[1]:.1f})", fill="red", anchor=tk.W)

        if self.image_coords_end:
            self.canvas.create_oval(self.image_coords_end[0]-5, self.image_coords_end[1]-5,
                                    self.image_coords_end[0]+5, self.image_coords_end[1]+5,
                                    fill="blue", outline="blue")
            if self.real_coords_end:
                self.canvas.create_text(self.image_coords_end[0]+15, self.image_coords_end[1]-10,
                                        text=f"({self.real_coords_end[0]:.1f},{self.real_coords_end[1]:.1f})", fill="blue", anchor=tk.W)


        # Draw curve points
        for px, py in self.pixel_points:
            self.canvas.create_oval(px-3, py-3, px+3, py+3, fill="green", outline="green")

    def pixel_to_real_coords(self, px, py):
        if not (self.image_coords_start and self.image_coords_end and self.real_coords_start and self.real_coords_end):
            return None, None

        # Determine scaling factors and offsets
        img_x_start, img_y_start = self.image_coords_start
        img_x_end, img_y_end = self.image_coords_end
        real_x_start, real_y_start = self.real_coords_start
        real_x_end, real_y_end = self.real_coords_end

        # Calculate pixel dimensions for the defined graph area
        pixel_range_x = img_x_end - img_x_start
        pixel_range_y = img_y_end - img_y_start # Note: Y-axis often inverted in images

        # Calculate real-world dimensions for the defined graph area
        real_range_x = real_x_end - real_x_start
        real_range_y = real_y_end - real_y_start

        if pixel_range_x == 0 or pixel_range_y == 0:
            messagebox.showerror("Error", "Pixel ranges for graph bounds are zero. Check your clicks.")
            return None, None

        # Calculate real x and y for the clicked pixel
        # Assuming linear mapping
        real_x = real_x_start + (px - img_x_start) * (real_range_x / pixel_range_x)
        
        # For Y-axis, we need to be careful if the image Y is inverted relative to graph Y
        # A common scenario is (0,0) at bottom-left and (max_x, max_y) at top-right
        # In this case, increasing pixel Y means decreasing real Y
        # Let's assume real Y increases upwards, so if img_y_end is "above" img_y_start (smaller pixel y value) for top-right
        # or if img_y_end is "below" img_y_start (larger pixel y value) for bottom-right
        
        # More robust: use a ratio from start to end
        real_y = real_y_start + (py - img_y_start) * (real_range_y / pixel_range_y)

        return real_x, real_y

    def sine_function(self, x, A, B, C, D):
        """General sine function for curve fitting."""
        return A * np.sin(B * x + C) + D

    def extract_formula(self):
        if not self.points_data['x'] or len(self.points_data['x']) < 4: # Need at least 4 points for 4 parameters
            messagebox.showerror("Error", "Please add at least 4 curve points to extract the formula.")
            return

        x_data = np.array(self.points_data['x'])
        y_data = np.array(self.points_data['y'])

        # Initial guess for the parameters
        # A: Amplitude (estimate from data max/min)
        # B: Frequency (estimate common frequency, maybe 1 or based on max_x)
        # C: Phase shift (can be anywhere, 0 is a good start)
        # D: Vertical shift (estimate from data mean)

        # Better initial guess for amplitude and vertical shift
        amp_guess = (np.max(y_data) - np.min(y_data)) / 2
        vert_shift_guess = np.mean(y_data)

        # For frequency B, if we have defined real_coords, we can make a slightly better guess.
        # Assuming at least one cycle happens across the graph's x-range.
        if self.real_coords_start and self.real_coords_end and (self.real_coords_end[0] - self.real_coords_start[0]) > 0:
             # Assume one cycle occurs across the visible x range, period T = x_range
             # Then B = 2*pi / T
             b_guess = 2 * np.pi / (self.real_coords_end[0] - self.real_coords_start[0])
             if b_guess == 0: b_guess = 1.0 # Avoid division by zero
        else:
            b_guess = 1.0 # Default if bounds not good

        initial_guess = [amp_guess, b_guess, 0.0, vert_shift_guess]

        try:
            popt, pcov = curve_fit(self.sine_function, x_data, y_data, p0=initial_guess, maxfev=5000)

            found_amplitude, found_frequency, found_phase_shift, found_vertical_shift = popt

            formula_text = (f"Extracted Formula:\n"
                            f"y = {found_amplitude:.2f} * sin({found_frequency:.2f} * x + {found_phase_shift:.2f}) + {found_vertical_shift:.2f}")
            self.label_formula.config(text=formula_text)
            messagebox.showinfo("Formula Extracted", formula_text)

            self.last_fitted_params = popt # Store for plotting

        except RuntimeError as e:
            messagebox.showerror("Error", f"Could not fit the curve: {e}\n"
                                          "Try adding more points or ensuring they closely follow a sine wave.")
            self.label_formula.config(text="Extracted Formula:\n(Failed to fit)")
        except ValueError as e:
            messagebox.showerror("Error", f"ValueError during fitting: {e}\n"
                                          "Check your data points and initial guess.")


    def show_fit_plot(self):
        if not hasattr(self, 'last_fitted_params') or not self.points_data['x']:
            messagebox.showerror("Error", "No formula has been extracted yet. Please extract formula first.")
            return

        x_data = np.array(self.points_data['x'])
        y_data = np.array(self.points_data['y'])

        # Create a finer range for plotting the fitted curve smoothly
        x_min = min(self.points_data['x']) if self.points_data['x'] else 0
        x_max = max(self.points_data['x']) if self.points_data['x'] else 10
        x_fit = np.linspace(x_min, x_max, 500)
        y_fit = self.sine_function(x_fit, *self.last_fitted_params)

        plt.figure(figsize=(10, 6))
        plt.plot(x_data, y_data, 'o', label='User Defined Points', markersize=5)
        plt.plot(x_fit, y_fit, 'r-',
                 label=f'Fitted Curve: y = {self.last_fitted_params[0]:.2f}sin({self.last_fitted_params[1]:.2f}x + {self.last_fitted_params[2]:.2f}) + {self.last_fitted_params[3]:.2f}')
        plt.title('User Points vs. Fitted Sine Wave')
        plt.xlabel('X (Real World)')
        plt.ylabel('Y (Real World)')
        plt.grid(True)
        plt.legend()
        plt.show()

# Run the application
if __name__ == "__main__":
    root = tk.Tk()
    app = GraphExtractorApp(root)
    root.mainloop()
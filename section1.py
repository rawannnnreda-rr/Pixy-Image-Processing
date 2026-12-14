
import cv2
import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk


# Main Window
root = tk.Tk()
root.title("Multimedia - Image Processing")
root.geometry("900x700")
root.configure(bg="#202B3C")

original_bgr = None
original_pil = None
current_path = None
photo = None


# Display Image
def display_image(img):
    global photo

    img = img.copy()
    img.thumbnail((700, 430))

    photo = ImageTk.PhotoImage(img)
    image_label.config(image=photo)


# Open Image
def open_image():
    global original_bgr, original_pil, current_path

    path = filedialog.askopenfilename(
        filetypes=[
            ("Image Files", "*.jpg *.jpeg *.png")
        ]
    )

    if not path:
        return

    original_bgr = cv2.imread(path)
    original_pil = Image.open(path).convert("RGB")
    current_path = path

    if original_bgr is None:
        messagebox.showerror("Error", "Cannot read image!")
        return

    display_image(original_pil)
    status_label.config(text="Image Loaded Successfully")


# Check Image
def check_image():
    if original_bgr is None:
        messagebox.showwarning("Warning", "Open an image first!")
        return False
    return True


# BGR Image
def show_bgr():
    if not check_image():
        return

    # Display BGR as RGB to demonstrate swapped colors
    img = Image.fromarray(original_bgr)
    display_image(img)
    status_label.config(text="BGR Image")


# RGB Image
def show_rgb():
    if not check_image():
        return

    img = cv2.cvtColor(
        original_bgr, cv2.COLOR_BGR2RGB
    )

    display_image(Image.fromarray(img))
    status_label.config(text="RGB Image")


# PIL Image
def show_pil():
    if not check_image():
        return

    img = Image.open(current_path).convert("RGB")
    display_image(img)
    status_label.config(text="Image using PIL")


# Resize Image
def resize_image():
    if not check_image():
        return

    img = original_pil.copy()

    print("Before Resizing:", img.size)

    img.thumbnail((340, 200))

    print("After Resizing:", img.size)

    display_image(img)
    status_label.config(text="Image Resized")


# Rotate Image
def rotate_image():
    if not check_image():
        return

    img = cv2.cvtColor(
        original_bgr, cv2.COLOR_BGR2RGB
    )

    rotated = cv2.rotate(
        img, cv2.ROTATE_90_COUNTERCLOCKWISE
    )

    display_image(Image.fromarray(rotated))
    status_label.config(text="Image Rotated 90°")


# Gray Scale
def grayscale_image():
    if not check_image():
        return

    img = cv2.imread(
        current_path, cv2.IMREAD_GRAYSCALE
    )

    display_image(Image.fromarray(img))
    status_label.config(text="Gray Scale Image")


# Binary Image
def binary_image():
    if not check_image():
        return

    img = cv2.imread(
        current_path, cv2.IMREAD_GRAYSCALE
    )

    thresh = 128

    binary = cv2.threshold(
        img, thresh, 255, cv2.THRESH_BINARY
    )[1]

    display_image(Image.fromarray(binary))
    status_label.config(text="Binary Image")


# GUI Title
title_label = tk.Label(
    root,
    text="Multimedia Image Processing",
    font=("Arial", 22, "bold"),
    bg="#202B3C",
    fg="white"
)
title_label.pack(pady=20)


# Image Preview
image_label = tk.Label(
    root,
    bg="#34445A",
    width=700,
    height=430
)
image_label.pack(pady=10)


# Buttons Frame
buttons_frame = tk.Frame(root, bg="#202B3C")
buttons_frame.pack(pady=15)


# Buttons
buttons = [
    ("Open Image", open_image),
    ("BGR Image", show_bgr),
    ("RGB Image", show_rgb),
    ("PIL Image", show_pil),
    ("Resize Image", resize_image),
    ("Rotate Image", rotate_image),
    ("Gray Scale", grayscale_image),
    ("Binary Image", binary_image)
]

for i, (text, command) in enumerate(buttons):
    btn = tk.Button(
        buttons_frame,
        text=text,
        command=command,
        width=17,
        height=2,
        font=("Arial", 10, "bold"),
        bg="#3976A8",
        fg="white",
        activebackground="#28577D"
    )

    btn.grid(
        row=i // 4,
        column=i % 4,
        padx=7,
        pady=7
    )


# Status
status_label = tk.Label(
    root,
    text="Please Open an Image",
    font=("Arial", 11),
    bg="#202B3C",
    fg="#AFCBE5"
)
status_label.pack(pady=15)


# Run GUI
root.mainloop()

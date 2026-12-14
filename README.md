# 🎨 Pixy – Image Processing Studio

<p align="center">
  <strong>A Desktop-Style Image Processing Application</strong>
  <br>
  Built with Python, FastAPI, React, and TypeScript.
</p>

<p align="center">
  <img src="frontend/src/assets/hero.png" alt="Pixy Preview" width="750">
</p>

---

## 📌 About the Project

**Pixy** is an interactive image processing application developed as part of the **INT353 – Multimedia Systems & Programming** course at Sinai University.

The application provides a user-friendly workspace for uploading, editing, transforming, and analyzing digital images through a collection of image processing techniques.

Pixy combines a modern React interface with a Python-based backend to make image processing operations accessible through an organized and easy-to-use interface.

## ✨ Main Features

- **Image Upload:** Upload images using file selection or drag and drop.
- **Image Editing:** Apply different image processing operations.
- **Before & After Comparison:** Compare original and processed images.
- **Image History:** Track previous editing operations and undo or redo changes.
- **Image Analysis:** View image information and histogram data.
- **Image Export:** Download processed images in PNG or JPEG format.
- **Organized Sections:** Access multimedia course operations through separate sections.

## 🧩 Multimedia Course Sections

Pixy includes the following practical sections:

| Section | Topic | Implemented Operations |
|---|---|---|
| Section 3 | Image Basics | OpenCV and PIL image loading, BGR to RGB conversion, resizing, rotation, grayscale, and binary thresholding |
| Section 4 | Image Transformations | Cropping, resizing, rescaling, and quantization |
| Section 5 | Color Models | CMY, CMYK, and HSV color conversions |
| Section 6 | Discrete Cosine Transform | DCT and inverse DCT using 8×8 image blocks |
| Section 7 | Wavelet Transform | Discrete Wavelet Transform (DWT) and multilevel decomposition using db5 |

## 🛠️ Technologies Used

### Frontend
- React
- TypeScript
- Vite
- CSS

### Backend
- Python
- FastAPI
- OpenCV
- NumPy
- Pillow
- SciPy
- PyWavelets

## 🏗️ Project Structure

```text
Pixy-Image-Processing/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── imaging/
│   │   └── services/
│   ├── scripts/
│   ├── tests/
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── api/
│       ├── components/
│       ├── hooks/
│       ├── tools/
│       └── utils/
│
├── section1.py
├── Pixy_Changes_Report.md
└── README.md
```

## 🚀 Installation & Setup

### Prerequisites

Make sure the following tools are installed:

- Python
- Node.js and npm
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/rawannnnreda-rr/Pixy-Image-Processing.git
cd Pixy-Image-Processing
```

### 2. Set Up the Backend

Open a terminal:

```bash
cd backend
py -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

Start the backend server:

```bash
py -m uvicorn main:app --reload
```

The backend API will be available at:

`http://127.0.0.1:8000`

API documentation:

`http://127.0.0.1:8000/docs`

### 3. Set Up the Frontend

Open a **second terminal**:

```bash
cd frontend
npm install
npm run dev
```

Vite will display the local frontend address in the terminal. Open that address in your browser.

## 🧪 Testing & Build

### Backend Tests

From the backend directory:

```bash
py -m unittest discover -s tests -t .
```

### Frontend Production Build

From the frontend directory:

```bash
npm run build
```

## 🎓 Academic Information

**Course:** INT353 – Multimedia Systems & Programming  
**University:** Sinai University – Kantara Branch  
**Academic Year:** 2026/2027

**Instructor:** Dr. AbdElmounem Ali

### Project Team

- Rawan Reda Mahmoud
- Rahma Galal Ramadan
- Alaa Farag Ahmed
- Hanan Adel Zaref
- Basmala Ahmed Anis

## 📂 Project Documentation

For more details about the implementation, project changes, testing information, and technical notes, see:

[`Pixy_Changes_Report.md`](Pixy_Changes_Report.md)

## 🔗 Repository

**GitHub:**  
https://github.com/rawannnnreda-rr/Pixy-Image-Processing

---

<p align="center">
  <strong>Pixy – Making Image Processing Simple and Interactive.</strong>
  <br>
  Developed with ❤️ as a Multimedia Systems & Programming Course Project.
</p>

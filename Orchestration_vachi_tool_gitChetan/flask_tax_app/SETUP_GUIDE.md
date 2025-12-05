# 🛠️ Setup Guide - Flask Tax Processing App

This guide will walk you through setting up the Flask web interface for your tax processing system.

---

## 📦 Quick Start (5 Minutes)

### For Windows Users:

1. **Copy the flask_tax_app folder** into your `vachi_crewai` project:
   ```
   vachi_crewai/
   ├── intelligent_orchestrator.py
   ├── tax_orchestration_main.py
   ├── tools/
   └── flask_tax_app/  ← Place here
   ```

2. **Navigate to flask_tax_app**:
   ```cmd
   cd vachi_crewai\flask_tax_app
   ```

3. **Create .env file**:
   ```cmd
   copy .env.example .env
   notepad .env
   ```
   Add your Gemini API key:
   ```
   GEMINI_API_KEY=your_actual_api_key_here
   ```

4. **Run the startup script**:
   ```cmd
   start.bat
   ```

5. **Open browser**:
   ```
   http://localhost:5000
   ```

Done! 🎉

---

## 📋 Detailed Setup Instructions

### Step 1: Prerequisites Check

Ensure you have:
- ✅ Python 3.11 or higher
- ✅ Your existing `vachi_crewai` project working
- ✅ Gemini API key
- ✅ All existing project files (intelligent_orchestrator.py, etc.)

**Verify Python version:**
```cmd
python --version
```

### Step 2: File Structure Setup

Your project should look like this:

```
vachi_crewai/
├── intelligent_orchestrator.py
├── tax_orchestration_main.py
├── cli_interface.py
├── intelligent_cli.py
├── tools/
│   └── tax_tools.py
├── agents/
│   └── tax_agents.py
├── utils/
│   ├── excel_processor.py
│   ├── document_generator.py
│   └── cover_letter_excel_processor.py
├── templates/                    # Document templates
├── static/logos/
├── config/
│   └── paths.py
└── flask_tax_app/               # NEW - Flask web interface
    ├── app.py
    ├── config.py
    ├── requirements.txt
    ├── .env.example
    ├── start.bat
    ├── templates/
    │   ├── index.html
    │   ├── processing.html
    │   ├── result.html
    │   └── error.html
    ├── static/
    │   ├── css/
    │   │   └── style.css
    │   └── js/
    │       ├── upload.js
    │       └── main.js
    └── uploads/                  # Auto-created for temp files
```

### Step 3: Install Dependencies

**Option A: Using start.bat (Recommended for Windows)**
```cmd
cd flask_tax_app
start.bat
```
The script will automatically create a virtual environment and install dependencies.

**Option B: Manual Installation**
```cmd
cd flask_tax_app

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 4: Configure Environment

1. **Copy the example environment file:**
   ```cmd
   copy .env.example .env
   ```

2. **Edit .env file:**
   ```cmd
   notepad .env
   ```

3. **Add your configuration:**
   ```env
   # Required
   GEMINI_API_KEY=your_actual_gemini_api_key

   # Optional (defaults are usually fine)
   FLASK_ENV=development
   FLASK_DEBUG=True
   HOST=0.0.0.0
   PORT=5000
   OUTPUT_BASE_DIR=D:\Vanshita sharma\Output
   ```

### Step 5: Verify File Paths

Open `app.py` and verify these paths:

**Line 18-19:** Path to parent directory
```python
PARENT_DIR = Path(__file__).parent.parent  # Should point to vachi_crewai/
sys.path.insert(0, str(PARENT_DIR))
```

**Line 158:** Output directory
```python
output_base = Path(r"D:\Vanshita sharma\Output")
```

If your output directory is different, either:
- Change it in `app.py`, or
- Set `OUTPUT_BASE_DIR` in `.env`

### Step 6: Test the Setup

1. **Start the server:**
   ```cmd
   python app.py
   ```

2. **Check for startup messages:**
   ```
   * Running on http://0.0.0.0:5000
   * Debug mode: on
   ```

3. **Open browser:**
   ```
   http://localhost:5000
   ```

4. **Verify the page loads** with:
   - Purple header
   - Prompt input field
   - File upload area
   - Submit button

---

## 🔧 Configuration Options

### Environment Variables (.env file)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | ✅ Yes | - | Your Gemini API key |
| `FLASK_ENV` | No | development | Environment (development/production) |
| `FLASK_DEBUG` | No | True | Enable debug mode |
| `HOST` | No | 0.0.0.0 | Server host |
| `PORT` | No | 5000 | Server port |
| `OUTPUT_BASE_DIR` | No | D:\Vanshita sharma\Output | Output directory |
| `SECRET_KEY` | No | Random | Session secret key |
| `MAX_CONTENT_LENGTH` | No | 52428800 | Max upload size (bytes) |

### Custom Branding

Edit `static/css/style.css`:

```css
:root {
    --purple-primary: #413178;  /* Change to your color */
    --purple-dark: #332658;
    --purple-light: #5a4499;
}
```

Edit `config.py`:

```python
APP_NAME = 'Tax Processing Orchestration'
COMPANY_NAME = 'Harshwal & Company LLP'
POWERED_BY = 'Vachi.ai'
PRIMARY_COLOR = '#413178'
```

---

## 🧪 Testing the Application

### Test 1: Tax Package Workflow

1. Go to http://localhost:5000
2. Enter prompt: "Generate tax package for ABC Nonprofit, preliminary draft"
3. Upload a cover letter Excel file
4. Fill in client name: "ABC Nonprofit Organization"
5. Click "Generate Documents"
6. Watch the processing page
7. Download files from results page

### Test 2: Engagement Letters

1. Enter prompt: "Create engagement letters for clients"
2. Upload client data Excel
3. Select:
   - Client Type: Exempt Organization
   - Firm: Harshwal
4. Click "Generate Documents"
5. Verify multiple letters are generated

### Test 3: Complete Workflow

1. Enter prompt: "Do everything for XYZ Corp"
2. Upload BOTH files:
   - Tax package Excel
   - Engagement letter Excel
3. Fill in all parameters
4. Click "Generate Documents"
5. Verify both tax package and engagement letters are created

---

## 🐛 Troubleshooting

### Problem: "Module not found: intelligent_orchestrator"

**Cause:** Flask app can't find your existing Python files

**Solution:**
1. Verify `flask_tax_app` is inside `vachi_crewai/`
2. Check `PARENT_DIR` in `app.py` (line 18)
3. Verify files exist:
   ```cmd
   dir ..\intelligent_orchestrator.py
   dir ..\tax_orchestration_main.py
   ```

### Problem: "GEMINI_API_KEY not found"

**Cause:** Environment variable not set

**Solution:**
1. Create `.env` file: `copy .env.example .env`
2. Edit `.env` and add your API key
3. Restart the Flask app

### Problem: "File not found" when downloading

**Cause:** Output directory path is wrong

**Solution:**
1. Check output directory: `D:\Vanshita sharma\Output`
2. Update in `.env`:
   ```env
   OUTPUT_BASE_DIR=D:\Vanshita sharma\Output
   ```
3. Or update in `app.py` (line 158)

### Problem: Port 5000 already in use

**Cause:** Another application is using port 5000

**Solution:**
1. Stop other Flask apps
2. Or change port in `.env`:
   ```env
   PORT=5001
   ```
3. Access at `http://localhost:5001`

### Problem: Upload fails

**Cause:** File too large or wrong format

**Solution:**
1. Verify file is .xlsx, .xls, or .csv
2. Check file size is under 50MB
3. Increase limit in `.env`:
   ```env
   MAX_CONTENT_LENGTH=104857600  # 100MB
   ```

### Problem: SSE stream not working

**Cause:** Browser or network issue

**Solution:**
1. Try different browser (Chrome recommended)
2. Check browser console (F12) for errors
3. Verify Flask is running with `threaded=True`
4. Disable browser extensions
5. Check firewall settings

---

## 🚀 Production Deployment

### For Production Use:

1. **Set production environment:**
   ```env
   FLASK_ENV=production
   FLASK_DEBUG=False
   SESSION_COOKIE_SECURE=True
   ```

2. **Generate secure secret key:**
   ```python
   import secrets
   print(secrets.token_hex(32))
   ```
   Add to `.env`:
   ```env
   SECRET_KEY=your_generated_secret_key
   ```

3. **Use Gunicorn (Linux) or Waitress (Windows):**
   
   **Windows (Waitress):**
   ```cmd
   pip install waitress
   waitress-serve --host 0.0.0.0 --port 5000 --threads 4 app:app
   ```
   
   **Linux (Gunicorn):**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 --timeout 300 app:app
   ```

4. **Set up HTTPS** (required for production)

5. **Configure firewall** to allow port 5000

6. **Set up process manager** (e.g., systemd, PM2)

---

## 📚 Additional Resources

### Documentation Files:
- `README.md` - Main documentation
- `SETUP_GUIDE.md` - This file
- `.env.example` - Environment variable template

### Key Files to Review:
- `app.py` - Main Flask application
- `config.py` - Configuration settings
- `static/js/main.js` - Frontend logic
- `templates/index.html` - Landing page

### Useful Commands:

```cmd
# Check Python version
python --version

# List installed packages
pip list

# Test if orchestrator works
cd ..
python intelligent_cli.py

# View Flask logs
python app.py  # Watch console output

# Stop Flask server
Ctrl + C
```

---

## ✅ Checklist

Before going live, verify:

- [ ] `.env` file created with correct API key
- [ ] All dependencies installed
- [ ] Flask app starts without errors
- [ ] Landing page loads in browser
- [ ] File upload works
- [ ] Test workflow completes successfully
- [ ] Files can be downloaded
- [ ] Output directory is accessible
- [ ] All existing Python modules found

---

## 🆘 Getting Help

If you encounter issues:

1. **Check logs:** Console output when running `python app.py`
2. **Browser console:** Press F12 and check Console tab
3. **Test existing system:** Run `intelligent_cli.py` to verify base system works
4. **Review paths:** Ensure all file paths are correct
5. **Restart:** Sometimes a simple restart fixes issues

---

## 🎉 Success!

If you can:
- ✅ Access http://localhost:5000
- ✅ Upload files
- ✅ See real-time progress
- ✅ Download generated files

**Congratulations! Your Flask tax processing app is working! 🚀**

---

Need more help? Check the main `README.md` or review the troubleshooting section above.

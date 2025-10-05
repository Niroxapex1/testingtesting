# System Dependencies Required for Production Hosting

## Required System Packages

### For Audio Processing (pydub/ffmpeg):
```
# Ubuntu/Debian:
sudo apt-get update
sudo apt-get install ffmpeg

# CentOS/RHEL:
sudo yum install ffmpeg

# macOS:
brew install ffmpeg
```

### For OCR (pytesseract):
```
# Ubuntu/Debian:
sudo apt-get install tesseract-ocr tesseract-ocr-eng

# CentOS/RHEL:
sudo yum install tesseract

# macOS:
brew install tesseract
```

### For Speech Recognition (optional):
```
# Ubuntu/Debian:
sudo apt-get install python-pyaudio python3-pyaudio portaudio19-dev
# Or just skip if not using speech recognition
```

## Hosting Platform Specific Instructions

### PythonAnywhere
- Use bash console to install system packages
- May need to request specific packages if restricted

### Heroku
- Use buildpacks or aptfile for system dependencies
- Create `.aptfile` with required packages:
```
ffmpeg
tesseract-ocr
tesseract-ocr-eng
```

### Railway/DigitalOcean/Render
- Use Docker for full control, or
- Use their system package installation features
- Most support apt/yum package managers

### AWS Elastic Beanstalk
- Use `.ebextensions` to install packages
- Or use custom AMI with pre-installed dependencies

## Verification Commands

After installing system dependencies, verify installations:

```bash
# Check ffmpeg
ffmpeg -version

# Check tesseract
tesseract --version

# Check python packages
python -c "import pydub; print('pydub OK')"
python -c "import pytesseract; print('pytesseract OK')"
```

## Troubleshooting

If packages fail to install:
1. Some hosting platforms restrict system package installation
2. Consider moving to Docker deployment
3. Use cloud alternatives:
   - Cloud OCR services (Google Vision, AWS Textract)
   - Cloud audio processing services
   - Alternative Python-only libraries

# 🔍 AI Code Quality Analyzer & Optimizer

A **portfolio-ready**, fully offline, multi-language code analysis tool that scans entire codebases for errors, security vulnerabilities, performance issues, dead code, and suggests new features.

## ✨ Features

| Category | What It Detects |
|----------|-----------------|
| 🐛 **Errors** | Syntax errors, mutable default args, bare except, resource leaks, long functions |
| 🔐 **Security** | OWASP Top 10, SQL injection, XSS, pickle/eval, hardcoded secrets, weak crypto |
| ⚡ **Performance** | O(n²) loops, string concat in loops, unnecessary copies, memory leaks |
| 🗑️ **Unused Code** | Dead functions, unused imports/variables, commented-out blocks, duplicates |
| ✨ **Features** | JWT auth, rate limiting, caching, logging, tests — with code scaffolding |
| 📊 **Summary** | Grade A-F score, downloadable HTML report |

## 🚀 Quick Start

```bash
# 1. Install dependency (just Gradio!)
pip install gradio

# 2. Run the app
python app.py

# 3. Open browser at:
# http://127.0.0.1:7860
```

## 📸 Usage

1. **Upload a ZIP** of your project (any programming language)
2. **OR paste code** directly in the text area
3. Click **🚀 Analyze Code**
4. Review the 6 tabbed analysis sections
5. **Download** the HTML report

## 🎯 Demo

Click **🎯 Run Demo** in the UI to analyze the included sample files with intentional bugs:
- `sample_code/demo_app.py` — Python with security + performance issues
- `sample_code/demo_app.js` — JavaScript with XSS, weak crypto, memory leaks
- `sample_code/demo_app.cpp` — C++ with buffer overflows, memory leaks

## 🌐 Languages Supported

Python, JavaScript, TypeScript, Java, C/C++, Go, Rust, PHP, Ruby, Swift, Kotlin, C#, Scala

## 📁 Project Structure

```
├── app.py                    # Main Gradio UI app
├── core_analyzer.py          # Orchestrator: ZIP extraction + routing
├── analyzers/
│   ├── error_analyzer.py     # Syntax + AST error detection
│   ├── unused_code_analyzer.py # Dead code, unused imports
│   ├── performance_analyzer.py # O(n²), memory, speed issues
│   ├── security_analyzer.py  # OWASP Top 10 vulnerability scanner
│   ├── feature_suggester.py  # AI feature recommendations
│   └── report_generator.py   # HTML report + A-F grading
├── sample_code/
│   ├── demo_app.py           # Python demo with intentional bugs
│   ├── demo_app.js           # JavaScript demo
│   └── demo_app.cpp          # C++ demo
└── requirements.txt
```

## 🐳 Docker Deployment

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install gradio
EXPOSE 7860
CMD ["python", "app.py"]
```

```bash
docker build -t code-analyzer .
docker run -p 7860:7860 code-analyzer
```

## 🌍 Deploy to Hugging Face Spaces

1. Create a new Space on [huggingface.co/spaces](https://huggingface.co/spaces)
2. Select **Gradio** as the SDK
3. Push this repo:
   ```bash
   git remote add hf https://huggingface.co/spaces/YOUR_USER/code-analyzer
   git push hf main
   ```

## 🔒 Privacy

**100% offline** — no code ever leaves your machine. No external API calls.

## 📄 License

MIT License - Free for personal and commercial use.

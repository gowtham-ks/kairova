<div align="center">

# 🌀 KAIROVA

### Your AI. Your Memory. Your Infrastructure. Your Control.

A self-hosted AI platform that remembers you, on a machine you control.

![License](https://img.shields.io/badge/license-Apache%202.0-blue)
![Python](https://img.shields.io/badge/python-3.13-3776AB)
![Status](https://img.shields.io/badge/status-early%20development-orange)
![PRs](https://img.shields.io/badge/PRs-welcome-brightgreen)

[Quick start](#-quick-start) · [Features](#-what-works-today) · [Roadmap](#-roadmap) · [Contribute](CONTRIBUTING.md)

</div>

## 💡 Why KAIROVA?

Most chats forget you when you close them. KAIROVA keeps what you choose to
save, uses it in new chats, and stores it on your own hardware or cloud VM.

## ✨ What works today

| | |
|---|---|
| 🧠 **Long-term memory** | Facts you save carry across every chat |
| ⚡ **Live streaming** | Replies appear as the model writes them |
| 🌍 **Access from anywhere** | Phone or laptop, privately through Tailscale |
| ☁️ **Cloud or local** | Your PC, home server or cloud VM |
| 🔐 **Private by design** | Password login, local data, no paid AI API |
| 💾 **Safe backups** | Daily snapshots, encrypted Google Drive sync, restore |
| 🪶 **Lightweight** | FastAPI and SQLite, no Node build |

## 🚀 Quick start

Needs Linux, Python 3 with `venv` and [Ollama](https://ollama.com).

```bash
git clone https://github.com/gowtham-ks/kairova.git && cd kairova
ollama pull qwen3.5:4b
./install.sh
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/ui

**From anywhere:** `sudo tailscale serve --bg --https=8443 http://127.0.0.1:8000`

**Drive backups:** create a Google OAuth client ("TVs and Limited Input devices"),
run `.venv/bin/python scripts/google_connect.py`, then create the key:

```bash
(umask 077; .venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" > config/backup.key)
```

Keep a copy of the key elsewhere, then restart KAIROVA.

## 🏗️ Architecture

```mermaid
flowchart LR
  U[You] --> W[Web UI] --> A[KAIROVA API]
  A --> M[Ollama models]
  A --> D[(Memory)]
  D --> L[Local backups] -->|encrypted| G[Google Drive]
```

## 🗺️ Roadmap

Everything below is **planned, not built yet**.

**Next**
- [ ] Memory receipts: see which memories shaped a reply
- [ ] Suggested memories you approve
- [ ] Model switcher, rename and search in the UI
- [ ] Docker install

**Intelligence**
- [ ] Chat with PDF, DOCX, TXT, Markdown and CSV files, with citations
- [ ] Research, coding, knowledge, assistant and system agents
- [ ] Tool permissions, sandboxing and approval for risky actions
- [ ] Context summaries and semantic memory search

**Platform**
- [ ] OpenAI-compatible and other model providers
- [ ] OneDrive, Dropbox, S3 and Google Cloud Storage
- [ ] One-click storage connection in the UI
- [ ] Resource monitor and optional cloud compute
- [ ] Multi-user accounts and roles
- [ ] React interface, plugins, API SDK and webhooks
- [ ] Voice, images and a mobile companion

## 🤝 Contribute

Beginners are welcome. Good places to start: UI improvements, Docker support,
a new storage provider or better docs. Read [CONTRIBUTING.md](CONTRIBUTING.md).

If KAIROVA interests you, give it a ⭐

## 🛡️ Security

Early, single-user software. Use localhost or a private network, not the public
internet. Local database and backups are unencrypted; Drive copies are encrypted.

## 📄 License

[Apache 2.0](LICENSE)

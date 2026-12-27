# KAIROVA

**Your AI. Your memory. Your infrastructure.**

A self-hosted AI platform that runs on your own machine and remembers what you tell it.

## What works today
- Streaming chat with local models through Ollama
- Saved conversations and long-term memories you can view and delete
- A lightweight web interface, no Node build
- Password login
- Scheduled backups, with optional encrypted Google Drive sync

## Install
Needs Linux, Python 3 (tested on 3.13) and [Ollama](https://ollama.com).

    git clone https://github.com/gowtham-ks/kairova.git kairova && cd kairova
    ollama pull qwen3.5:4b
    ./install.sh

## Google Drive backups (optional)
1. In Google Cloud, enable the Drive API and create an OAuth client of type
   "TVs and Limited Input devices".
2. Run `.venv/bin/python scripts/google_connect.py`.
3. Create a backup key, then store a copy of it away from this machine:

       (umask 077; .venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())" > config/backup.key)

## Security
Keep KAIROVA on localhost or a private network such as Tailscale.
It is early software built for a single user. Do not expose it to the internet.

## Roadmap
Model switching, document chat (RAG), agents with approval, resource monitor,
memory receipts.

## License
Apache 2.0

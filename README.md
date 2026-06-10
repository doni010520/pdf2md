# PDF → MD

Conversor de PDF para Markdown. Upload múltiplos PDFs via drag & drop, recebe os `.md` prontos.

## Stack

- **Backend:** FastAPI + PyMuPDF
- **Frontend:** HTML/CSS/JS vanilla
- **Deploy:** Docker (Easypanel-ready)

## Rodar local

```bash
docker compose up --build
# Acessa em http://localhost:8000
```

## Deploy no Easypanel

1. Crie um app do tipo **Docker** no Easypanel
2. Aponte para o repositório Git
3. O Easypanel vai buildar o Dockerfile automaticamente
4. Configure a porta **8000**
5. Ative o domínio/SSL

### Configuração Easypanel

- **Build:** Dockerfile (raiz do projeto)
- **Port:** 8000
- **Health check:** `GET /health`

## API

```
POST /convert
Content-Type: multipart/form-data
files: [PDF files]

→ 1 arquivo: retorna .md direto
→ N arquivos: retorna .zip com todos os .md
```

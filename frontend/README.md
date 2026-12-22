# TDTU Student Assistant — Frontend

Web client for the TDTU Student Assistant API, supporting real-time Server-Sent Events (SSE) streaming, pipeline step tracing, citation inspection with inline PDF page preview, and switching between local and remote (Google Colab) backends.

## Stack

- React 19, TypeScript 5.8
- Vite 6, Tailwind CSS v4
- `react-markdown`, `remark-gfm`, `remark-math`, `rehype-katex`

## Development

Ensure the FastAPI backend is running at `http://127.0.0.1:8000` (or configure a Colab tunnel URL directly from the sidebar):

```bash
# From repository root
uvicorn src.api.main:app --host 127.0.0.1 --port 8000 --reload
```

Install dependencies and start the development server (runs at `http://localhost:3000`):

```bash
npm install
npm run dev
```

Type-check and build for production:

```bash
npm run lint
npm run build
```

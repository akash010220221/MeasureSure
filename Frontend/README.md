# MeasureSure — Frontend

React 19 + Vite + Tailwind CSS 4. Setup, configuration and deployment are
described in the [main README](../README.md).

```powershell
npm install
npm run dev      # http://localhost:5173 (proxies /api to Django on 127.0.0.1:8000)
npm run lint
npm run build    # output in dist/
```

Optional settings go in `.env.local` — see [.env.example](.env.example).

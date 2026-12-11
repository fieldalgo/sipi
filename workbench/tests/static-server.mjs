// The drivers' static file server: `SIPI_PYTHON -u <staticServer> 0 --bind 127.0.0.1 --directory DIR`
// serves like `python -m http.server` without its reverse DNS lookup (see static_server.py).
import {fileURLToPath} from 'node:url';

export const staticServer = fileURLToPath(new URL('./static_server.py', import.meta.url));

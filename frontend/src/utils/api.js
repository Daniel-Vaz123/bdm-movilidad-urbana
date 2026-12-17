import axios from "axios";

// All requests use relative paths — works with Vite proxy locally
// and with a single tunnel on port 5173 in production.
const api = axios.create({ baseURL: "/api", headers: { "Content-Type": "application/json" } });
export default api;
import { API_URL, errorDeApi, pedir, tokens } from "./api";

// Servicio de autenticación JWT
const APIServiceAuth = {
  haySesion() {
    return Boolean(tokens.access());
  },

  // POST /auth/login/  -> {access, refresh}
  async iniciarSesion(username, password) {
    let respuesta;
    try {
      respuesta = await fetch(`${API_URL}/auth/login/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
    } catch {
      throw errorDeApi(0, null);
    }
    const datos = await respuesta.json().catch(() => null);
    if (!respuesta.ok) throw errorDeApi(respuesta.status, datos);
    tokens.guardar(datos.access, datos.refresh);
  },

  // GET /auth/me/  -> {id, username, nombre, rol}
  usuarioActual() {
    return pedir("/auth/me/");
  },

  // POST /auth/logout/  -> Django pone el refresh en la lista negra
  async cerrarSesion() {
    try {
      await pedir("/auth/logout/", { method: "POST", body: JSON.stringify({ refresh: tokens.refresh() }) }, false);
    } finally {
      tokens.borrar();
    }
  },
};

export default APIServiceAuth;

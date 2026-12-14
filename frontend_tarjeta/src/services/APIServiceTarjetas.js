import { pedir } from "./api";

// Servicio del CRUD de tarjetas: /api/v0/tarjetas/
const APIServiceTarjetas = {
  // GET /tarjetas/?page=1&search=...&estado=activa
  listar(pagina = 1, busqueda = "", estado = "") {
    const parametros = new URLSearchParams({ page: pagina });
    if (busqueda) parametros.append("search", busqueda);
    if (estado) parametros.append("estado", estado);
    return pedir(`/tarjetas/?${parametros}`);
  },

  // POST /tarjetas/  -> también crea su cuenta interna (numero_cuenta)
  crear(tarjeta) {
    return pedir("/tarjetas/", { method: "POST", body: JSON.stringify(tarjeta) });
  },

  // PUT /tarjetas/10/
  actualizar(id, tarjeta) {
    return pedir(`/tarjetas/${id}/`, { method: "PUT", body: JSON.stringify(tarjeta) });
  },

  // PATCH /tarjetas/10/  -> ej: {"estado": "bloqueada"}
  actualizarParcial(id, cambios) {
    return pedir(`/tarjetas/${id}/`, { method: "PATCH", body: JSON.stringify(cambios) });
  },

  // DELETE /tarjetas/10/
  eliminar(id) {
    return pedir(`/tarjetas/${id}/`, { method: "DELETE" });
  },
};

export default APIServiceTarjetas;

import { pedir } from "./api";

// Servicio de movimientos: /api/v0/movimientos/
const APIServiceMovimientos = {
  // GET /movimientos/?page=1&estado=completado
  listar(pagina = 1, estado = "") {
    const parametros = new URLSearchParams({ page: pagina });
    if (estado) parametros.append("estado", estado);
    return pedir(`/movimientos/?${parametros}`);
  },

  // PATCH /movimientos/7/  -> solo se puede cambiar el estado
  cambiarEstado(id, estado) {
    return pedir(`/movimientos/${id}/`, { method: "PATCH", body: JSON.stringify({ estado }) });
  },
};

export default APIServiceMovimientos;

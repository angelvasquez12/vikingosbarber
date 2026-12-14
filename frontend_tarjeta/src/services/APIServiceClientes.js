import { pedir } from "./api";

// Servicio del CRUD de clientes: /api/v0/clientes/
const APIServiceClientes = {
  // GET /clientes/?page=1&search=juan  -> {count, results: [...]}
  listar(pagina = 1, busqueda = "") {
    const parametros = new URLSearchParams({ page: pagina });
    if (busqueda) parametros.append("search", busqueda);
    return pedir(`/clientes/?${parametros}`);
  },

  // POST /clientes/  -> 201
  crear(cliente) {
    return pedir("/clientes/", { method: "POST", body: JSON.stringify(cliente) });
  },

  // PUT /clientes/5/  -> todos los campos
  actualizar(id, cliente) {
    return pedir(`/clientes/${id}/`, { method: "PUT", body: JSON.stringify(cliente) });
  },

  // PATCH /clientes/5/  -> solo algunos campos (ej: activo)
  actualizarParcial(id, cambios) {
    return pedir(`/clientes/${id}/`, { method: "PATCH", body: JSON.stringify(cambios) });
  },

  // DELETE /clientes/5/  -> 204
  eliminar(id) {
    return pedir(`/clientes/${id}/`, { method: "DELETE" });
  },
};

export default APIServiceClientes;

import { pedir } from "./api";

// Compras en MICRO-STORE (sistema del profesor).
// React llama a MI Django (/api/v0/tienda/...) y Django llama a MICRO-STORE (/api/v1/...).
const APIServiceTienda = {
  // GET /tienda/productos/  -> catálogo de la tienda
  productos() {
    return pedir("/tienda/productos/");
  },

  // GET /tienda/compras/?page=1  -> compras pagadas con mis tarjetas
  compras(pagina = 1) {
    return pedir(`/tienda/compras/?page=${pagina}`);
  },

  // POST /tienda/compras/  {tarjeta, items: [{product_id, quantity}]}
  comprar(tarjeta, items) {
    return pedir("/tienda/compras/", { method: "POST", body: JSON.stringify({ tarjeta, items }) });
  },

  // GET /tienda/compras/7/seguimiento/  -> estado del pedido en la tienda
  seguimiento(id) {
    return pedir(`/tienda/compras/${id}/seguimiento/`);
  },
};

export default APIServiceTienda;

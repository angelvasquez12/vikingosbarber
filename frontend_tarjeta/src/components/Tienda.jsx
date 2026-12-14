import { useEffect, useState } from "react";
import { pesos, textoDeError } from "../services/api";
import APIServiceTarjetas from "../services/APIServiceTarjetas";
import APIServiceTienda from "../services/APIServiceTienda";
import Paginacion from "./Paginacion";

// Comprar productos de MICRO-STORE pagando con una tarjeta de mi sistema.
// Flujo: React -> mi Django (/api/v0/tienda/) -> MICRO-STORE (/api/v1/)
export default function Tienda() {
  const [productos, setProductos] = useState([]);
  const [carrito, setCarrito] = useState({}); // { idProducto: cantidad }
  const [textoTarjeta, setTextoTarjeta] = useState("");
  const [opcionesTarjeta, setOpcionesTarjeta] = useState([]);
  const [tarjeta, setTarjeta] = useState("");
  const [comprando, setComprando] = useState(false);
  const [mensaje, setMensaje] = useState(null);

  // Historial de compras
  const [compras, setCompras] = useState([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [estados, setEstados] = useState({}); // { idCompra: "In transit" }

  useEffect(() => {
    cargarProductos();
  }, []);

  useEffect(() => {
    cargarCompras();
  }, [pagina]);

  // SERVICIO 1: catálogo de la tienda
  async function cargarProductos() {
    try {
      setProductos(await APIServiceTienda.productos());
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "el catálogo") });
    }
  }

  async function cargarCompras() {
    try {
      const respuesta = await APIServiceTienda.compras(pagina);
      setCompras(respuesta.results);
      setTotal(respuesta.count);
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "el historial") });
    }
  }

  async function buscarTarjetas() {
    try {
      const respuesta = await APIServiceTarjetas.listar(1, textoTarjeta.trim(), "activa");
      setOpcionesTarjeta(respuesta.results);
      if (respuesta.results.length === 0) setMensaje({ tipo: "error", texto: "No se encontraron tarjetas activas." });
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "tarjetas") });
    }
  }

  function cambiarCantidad(idProducto, cantidad) {
    const nuevo = { ...carrito };
    if (cantidad > 0) nuevo[idProducto] = cantidad;
    else delete nuevo[idProducto];
    setCarrito(nuevo);
  }

  // Productos del carrito con su precio, para mostrar el total
  const lineas = productos
    .filter((p) => carrito[p.id])
    .map((p) => ({ ...p, cantidad: carrito[p.id], subtotal: Number(p.precio) * carrito[p.id] }));
  const totalCarrito = lineas.reduce((suma, l) => suma + l.subtotal, 0);

  // SERVICIO 2: crear el pedido y pagarlo con la tarjeta
  async function comprar() {
    setComprando(true);
    setMensaje(null);
    try {
      const items = lineas.map((l) => ({ product_id: l.id, quantity: l.cantidad }));
      const respuesta = await APIServiceTienda.comprar(Number(tarjeta), items);
      setMensaje({
        tipo: "exito",
        texto: `Compra pagada por ${pesos(respuesta.movimiento.monto)}. Código de seguimiento: ${respuesta.pedido.tracking_code}`,
      });
      setCarrito({});
      setOpcionesTarjeta([]);
      setTarjeta("");
      cargarProductos(); // el stock de la tienda cambió
      cargarCompras();
    } catch (error) {
      if (error.status === 400 && error.datos) {
        // Errores de validación: tarjeta sin saldo, producto inexistente...
        const textos = Object.values(error.datos).flat().join(" ");
        setMensaje({ tipo: "error", texto: textos });
      } else {
        setMensaje({ tipo: "error", texto: textoDeError(error, "la compra") });
      }
    } finally {
      setComprando(false);
    }
  }

  // SERVICIO 3: seguimiento del pedido en la tienda
  async function verSeguimiento(compra) {
    try {
      const respuesta = await APIServiceTienda.seguimiento(compra.id);
      setEstados({ ...estados, [compra.id]: respuesta.pedido.status_label });
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "el pedido en MICRO-STORE") });
    }
  }

  return (
    <main>
      <div className="cabecera">
        <h1>Comprar en MICRO-STORE</h1>
      </div>
      <p className="texto-suave">
        Los productos vienen de la API del profesor (/api/v1/). El pago se descuenta de una tarjeta de este sistema.
      </p>

      {mensaje && <p className={`mensaje ${mensaje.tipo}`}>{mensaje.texto}</p>}

      <h2>Catálogo</h2>
      {productos.length === 0 ? (
        <p className="mensaje info">No hay productos para mostrar.</p>
      ) : (
        <div className="tabla">
          <table>
            <thead>
              <tr>
                <th>SKU</th>
                <th>Producto</th>
                <th>Categoría</th>
                <th>Precio</th>
                <th>Stock</th>
                <th>Cantidad</th>
              </tr>
            </thead>
            <tbody>
              {productos.map((p) => (
                <tr key={p.id}>
                  <td className="codigo">{p.sku}</td>
                  <td>{p.nombre}</td>
                  <td>{p.categoria}</td>
                  <td className="numero">{pesos(p.precio)}</td>
                  <td className="numero">{p.stock}</td>
                  <td>
                    <input
                      className="cantidad"
                      type="number"
                      min="0"
                      max={p.stock}
                      value={carrito[p.id] ?? 0}
                      onChange={(e) => cambiarCantidad(p.id, Number(e.target.value))}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {lineas.length > 0 && (
        <div className="caja formulario">
          <h2>Pagar compra</h2>
          <ul className="resumen">
            {lineas.map((l) => (
              <li key={l.id}>{l.cantidad} × {l.nombre} = {pesos(l.subtotal)}</li>
            ))}
          </ul>
          <p><strong>Total: {pesos(totalCarrito)}</strong></p>

          <label>
            Tarjeta con la que pagas
            <div className="fila">
              <input
                value={textoTarjeta}
                onChange={(e) => setTextoTarjeta(e.target.value)}
                placeholder="Cliente, RUT o número de tarjeta"
              />
              <button type="button" className="boton secundario" onClick={buscarTarjetas}>Buscar</button>
            </div>
            {opcionesTarjeta.length > 0 && (
              <select value={tarjeta} onChange={(e) => setTarjeta(e.target.value)}>
                <option value="">Elige una tarjeta…</option>
                {opcionesTarjeta.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.cliente_nombre} · {t.numero_enmascarado} · saldo {pesos(t.saldo)}
                  </option>
                ))}
              </select>
            )}
          </label>

          <div className="botones">
            <button className="boton acento" onClick={comprar} disabled={!tarjeta || comprando}>
              {comprando ? "Comprando..." : "Comprar y pagar"}
            </button>
            <button className="boton secundario" onClick={() => setCarrito({})}>Vaciar</button>
          </div>
        </div>
      )}

      <h2>Compras pagadas con mis tarjetas</h2>
      {compras.length === 0 ? (
        <p className="mensaje info">Aún no hay compras en MICRO-STORE.</p>
      ) : (
        <div className="tabla">
          <table>
            <thead>
              <tr>
                <th>Referencia</th>
                <th>Fecha</th>
                <th>Código de seguimiento</th>
                <th>Monto</th>
                <th>Estado del pedido</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {compras.map((c) => (
                <tr key={c.id}>
                  <td className="codigo">{c.referencia_operacion}</td>
                  <td>{new Date(c.fecha).toLocaleString("es-CL")}</td>
                  <td className="codigo">{c.destino_identificador}</td>
                  <td className="numero">{pesos(c.monto)}</td>
                  <td>{estados[c.id] ?? "—"}</td>
                  <td>
                    <button className="enlace" onClick={() => verSeguimiento(c)}>Ver seguimiento</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <Paginacion pagina={pagina} total={total} nombre="compras" onCambiar={setPagina} />
    </main>
  );
}

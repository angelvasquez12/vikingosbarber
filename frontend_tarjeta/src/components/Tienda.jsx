import { useEffect, useState } from "react";
import { pesos, textoDeError } from "../services/api";
import APIServiceTarjetas from "../services/APIServiceTarjetas";
import APIServiceTienda from "../services/APIServiceTienda";
import Paginacion from "./Paginacion";


export default function Tienda() {
  const [productos, setProductos] = useState([]);
  const [carrito, setCarrito] = useState({}); 
  const [textoTarjeta, setTextoTarjeta] = useState("");
  const [opcionesTarjeta, setOpcionesTarjeta] = useState([]);
  const [tarjeta, setTarjeta] = useState("");
  const [comprando, setComprando] = useState(false);
  const [mensaje, setMensaje] = useState(null);

  const [compras, setCompras] = useState([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [estados, setEstados] = useState({}); 
  useEffect(() => {
    cargarProductos();
  }, []);

  useEffect(() => {
    cargarCompras();
  }, [pagina]);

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

  const lineas = productos
    .filter((p) => carrito[p.id])
    .map((p) => ({ ...p, cantidad: carrito[p.id], subtotal: Number(p.precio) * carrito[p.id] }));
  const totalCarrito = lineas.reduce((suma, l) => suma + l.subtotal, 0);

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
      cargarProductos();
      cargarCompras();
    } catch (error) {
      if (error.status === 400 && error.datos) {

        const textos = Object.values(error.datos).flat().join(" ");
        setMensaje({ tipo: "error", texto: textos });
      } else {
        setMensaje({ tipo: "error", texto: textoDeError(error, "la compra") });
      }
    } finally {
      setComprando(false);
    }
  }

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

import { useEffect, useState } from "react";
import { pesos, textoDeError } from "../services/api";
import APIServiceMovimientos from "../services/APIServiceMovimientos";
import Paginacion from "./Paginacion";

// Listado de movimientos (internos y con otros bancos/sistemas)
export default function Movimientos() {
  const [movimientos, setMovimientos] = useState([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [estado, setEstado] = useState("");
  const [cargando, setCargando] = useState(false);
  const [mensaje, setMensaje] = useState(null);

  useEffect(() => {
    cargarMovimientos();
  }, [pagina, estado]);

  async function cargarMovimientos() {
    setCargando(true);
    try {
      const datos = await APIServiceMovimientos.listar(pagina, estado);
      setMovimientos(datos.results);
      setTotal(datos.count);
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "la lista de movimientos") });
    } finally {
      setCargando(false);
    }
  }

  // PATCH: un movimiento pendiente se puede completar o rechazar
  async function cambiarEstado(movimiento, nuevoEstado) {
    try {
      await APIServiceMovimientos.cambiarEstado(movimiento.id, nuevoEstado);
      setMensaje({ tipo: "exito", texto: `Movimiento ${movimiento.referencia_operacion} marcado como ${nuevoEstado}.` });
      cargarMovimientos();
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "el movimiento") });
    }
  }

  return (
    <main>
      <div className="cabecera">
        <h1>Movimientos</h1>
      </div>

      {mensaje && <p className={`mensaje ${mensaje.tipo}`}>{mensaje.texto}</p>}

      <div className="filtros">
        <select value={estado} onChange={(e) => { setPagina(1); setEstado(e.target.value); }}>
          <option value="">Todos los estados</option>
          <option value="pendiente">Pendientes</option>
          <option value="completado">Completados</option>
          <option value="rechazado">Rechazados</option>
        </select>
      </div>

      {cargando ? (
        <p className="mensaje info">Cargando...</p>
      ) : movimientos.length === 0 ? (
        <p className="mensaje info">No hay movimientos para mostrar.</p>
      ) : (
        <div className="tabla">
          <table>
            <thead>
              <tr>
                <th>Referencia</th>
                <th>Fecha</th>
                <th>Origen</th>
                <th>Destino</th>
                <th>Monto</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {movimientos.map((m) => (
                <tr key={m.id}>
                  <td className="codigo">{m.referencia_operacion}</td>
                  <td>{new Date(m.fecha).toLocaleString("es-CL")}</td>
                  <td>{m.origen_banco}</td>
                  <td>{m.destino_banco}</td>
                  <td className="numero">{pesos(m.monto)}</td>
                  <td><span className={`etiqueta ${m.estado}`}>{m.estado}</span></td>
                  <td className="acciones">
                    {m.estado === "pendiente" && (
                      <>
                        <button className="enlace" onClick={() => cambiarEstado(m, "completado")}>Completar</button>
                        <button className="enlace peligro" onClick={() => cambiarEstado(m, "rechazado")}>Rechazar</button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Paginacion pagina={pagina} total={total} nombre="movimientos" onCambiar={setPagina} />
    </main>
  );
}

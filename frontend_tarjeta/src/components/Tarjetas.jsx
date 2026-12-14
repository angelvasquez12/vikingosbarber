import { useEffect, useState } from "react";
import { pesos, textoDeError } from "../services/api";
import APIServiceTarjetas from "../services/APIServiceTarjetas";
import Paginacion from "./Paginacion";
import TarjetaFormulario from "./TarjetaFormulario";

// Pantalla del CRUD de tarjetas
export default function Tarjetas() {
  const [tarjetas, setTarjetas] = useState([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [busqueda, setBusqueda] = useState("");
  const [textoBuscar, setTextoBuscar] = useState("");
  const [estado, setEstado] = useState("");
  const [cargando, setCargando] = useState(false);
  const [mensaje, setMensaje] = useState(null);

  const [formulario, setFormulario] = useState(null); // null = cerrado
  const [errores, setErrores] = useState(null);
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    cargarTarjetas();
  }, [pagina, busqueda, estado]);

  // READ
  async function cargarTarjetas() {
    setCargando(true);
    try {
      const datos = await APIServiceTarjetas.listar(pagina, busqueda, estado);
      setTarjetas(datos.results);
      setTotal(datos.count);
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "la lista de tarjetas") });
    } finally {
      setCargando(false);
    }
  }

  function buscar(evento) {
    evento.preventDefault();
    setPagina(1);
    setBusqueda(textoBuscar.trim());
  }

  function abrirFormulario(tarjeta = {}) {
    setErrores(null);
    setMensaje(null);
    setFormulario(tarjeta);
  }

  // CREATE (POST) y UPDATE (PUT)
  async function guardar(datos) {
    setGuardando(true);
    setErrores(null);
    try {
      if (formulario.id) {
        await APIServiceTarjetas.actualizar(formulario.id, datos);
        setMensaje({ tipo: "exito", texto: "Tarjeta actualizada." });
      } else {
        const nueva = await APIServiceTarjetas.crear(datos);
        setMensaje({ tipo: "exito", texto: `Tarjeta creada. Número de cuenta: ${nueva.numero_cuenta}` });
      }
      setFormulario(null);
      cargarTarjetas();
    } catch (error) {
      if (error.status === 400) {
        setErrores(error.datos);
      } else {
        setErrores({ detail: textoDeError(error, "la tarjeta") });
      }
    } finally {
      setGuardando(false);
    }
  }

  // UPDATE parcial (PATCH): bloquear o activar
  async function cambiarEstado(tarjeta) {
    const nuevoEstado = tarjeta.estado === "activa" ? "bloqueada" : "activa";
    try {
      await APIServiceTarjetas.actualizarParcial(tarjeta.id, { estado: nuevoEstado });
      setMensaje({ tipo: "exito", texto: `Tarjeta ${tarjeta.numero_enmascarado} ahora está ${nuevoEstado}.` });
      cargarTarjetas();
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "la tarjeta") });
    }
  }

  // DELETE
  async function eliminar(tarjeta) {
    if (!window.confirm(`¿Eliminar la tarjeta ${tarjeta.numero_enmascarado}?`)) return;
    try {
      await APIServiceTarjetas.eliminar(tarjeta.id);
      setMensaje({ tipo: "exito", texto: "Tarjeta eliminada." });
      cargarTarjetas();
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "la tarjeta") });
    }
  }

  function copiar(texto) {
    navigator.clipboard?.writeText(texto);
    setMensaje({ tipo: "exito", texto: `Número de cuenta copiado: ${texto}` });
  }

  return (
    <main>
      <div className="cabecera">
        <h1>Tarjetas</h1>
        <button className="boton acento" onClick={() => abrirFormulario()}>+ Nueva tarjeta</button>
      </div>

      {mensaje && <p className={`mensaje ${mensaje.tipo}`}>{mensaje.texto}</p>}

      {formulario && (
        <TarjetaFormulario
          key={formulario.id ?? "nueva"}
          tarjetaInicial={formulario}
          errores={errores}
          guardando={guardando}
          onGuardar={guardar}
          onCancelar={() => setFormulario(null)}
        />
      )}

      <form className="filtros" onSubmit={buscar}>
        <input
          value={textoBuscar}
          onChange={(e) => setTextoBuscar(e.target.value)}
          placeholder="Buscar por cliente, RUT o número"
        />
        <select value={estado} onChange={(e) => { setPagina(1); setEstado(e.target.value); }}>
          <option value="">Todos los estados</option>
          <option value="activa">Activas</option>
          <option value="bloqueada">Bloqueadas</option>
          <option value="inactiva">Inactivas</option>
        </select>
        <button type="submit" className="boton">Buscar</button>
      </form>

      {cargando ? (
        <p className="mensaje info">Cargando...</p>
      ) : tarjetas.length === 0 ? (
        <p className="mensaje info">No hay tarjetas para mostrar.</p>
      ) : (
        <div className="tabla">
          <table>
            <thead>
              <tr>
                <th>Número</th>
                <th>Cliente</th>
                <th>Saldo</th>
                <th>Estado</th>
                <th>N° de cuenta</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {tarjetas.map((t) => (
                <tr key={t.id}>
                  <td>{t.numero_enmascarado}</td>
                  <td>{t.cliente_nombre}</td>
                  <td className="numero">{pesos(t.saldo)}</td>
                  <td><span className={`etiqueta ${t.estado}`}>{t.estado}</span></td>
                  <td>
                    {t.numero_cuenta ? (
                      <button className="enlace codigo" title="Copiar" onClick={() => copiar(t.numero_cuenta)}>
                        {t.numero_cuenta.slice(0, 8)}…
                      </button>
                    ) : "—"}
                  </td>
                  <td className="acciones">
                    <button className="enlace" onClick={() => abrirFormulario(t)}>Editar</button>
                    <button className="enlace" onClick={() => cambiarEstado(t)}>
                      {t.estado === "activa" ? "Bloquear" : "Activar"}
                    </button>
                    <button className="enlace peligro" onClick={() => eliminar(t)}>Eliminar</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <Paginacion pagina={pagina} total={total} nombre="tarjetas" onCambiar={setPagina} />
    </main>
  );
}

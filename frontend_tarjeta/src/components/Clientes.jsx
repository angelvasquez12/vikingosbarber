import { useEffect, useState } from "react";
import { textoDeError } from "../services/api";
import APIServiceClientes from "../services/APIServiceClientes";
import ClienteFormulario from "./ClienteFormulario";
import ClienteTabla from "./ClienteTabla";
import Paginacion from "./Paginacion";

// Pantalla del CRUD de clientes (GET, POST, PUT, PATCH, DELETE)
export default function Clientes() {
  const [clientes, setClientes] = useState([]);
  const [total, setTotal] = useState(0);
  const [pagina, setPagina] = useState(1);
  const [busqueda, setBusqueda] = useState("");
  const [textoBuscar, setTextoBuscar] = useState("");
  const [cargando, setCargando] = useState(false);
  const [mensaje, setMensaje] = useState(null); // { tipo: "exito" | "error", texto }

  // null = formulario cerrado; {} = nuevo cliente; {id, ...} = editando
  const [formulario, setFormulario] = useState(null);
  const [errores, setErrores] = useState(null);
  const [guardando, setGuardando] = useState(false);

  // READ: se vuelve a cargar cada vez que cambia la página o la búsqueda
  useEffect(() => {
    cargarClientes();
  }, [pagina, busqueda]);

  async function cargarClientes() {
    setCargando(true);
    try {
      const datos = await APIServiceClientes.listar(pagina, busqueda);
      setClientes(datos.results);
      setTotal(datos.count);
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "la lista de clientes") });
    } finally {
      setCargando(false);
    }
  }

  function buscar(evento) {
    evento.preventDefault();
    setPagina(1);
    setBusqueda(textoBuscar.trim());
  }

  function abrirFormulario(cliente = {}) {
    setErrores(null);
    setMensaje(null);
    setFormulario(cliente);
  }

  // CREATE (POST) y UPDATE (PUT)
  async function guardar(datos) {
    setGuardando(true);
    setErrores(null);
    try {
      if (formulario.id) {
        await APIServiceClientes.actualizar(formulario.id, datos);
        setMensaje({ tipo: "exito", texto: `Cliente ${datos.nombre} actualizado.` });
      } else {
        await APIServiceClientes.crear(datos);
        setMensaje({ tipo: "exito", texto: `Cliente ${datos.nombre} creado.` });
      }
      setFormulario(null);
      cargarClientes();
    } catch (error) {
      // 400 = errores de validación de Django: se muestran bajo cada campo
      if (error.status === 400) {
        setErrores(error.datos);
      } else {
        setErrores({ detail: textoDeError(error, "el cliente") });
      }
    } finally {
      setGuardando(false);
    }
  }

  // UPDATE parcial (PATCH): activar o desactivar
  async function cambiarActivo(cliente) {
    try {
      await APIServiceClientes.actualizarParcial(cliente.id, { activo: !cliente.activo });
      setMensaje({
        tipo: "exito",
        texto: `Cliente ${cliente.nombre} ${cliente.activo ? "desactivado" : "activado"}.`,
      });
      cargarClientes();
    } catch (error) {
      setMensaje({ tipo: "error", texto: textoDeError(error, "el cliente") });
    }
  }

  // DELETE
  async function eliminar(cliente) {
    if (!window.confirm(`¿Eliminar a ${cliente.nombre}? Esta acción no se puede deshacer.`)) return;
    try {
      await APIServiceClientes.eliminar(cliente.id);
      setMensaje({ tipo: "exito", texto: `Cliente ${cliente.nombre} eliminado.` });
      // Si era el último de la página, volvemos a la anterior
      if (clientes.length === 1 && pagina > 1) {
        setPagina(pagina - 1);
      } else {
        cargarClientes();
      }
    } catch (error) {
      // 403 = no es administrador · 404 = ya no existe · 409 = tiene movimientos
      setMensaje({ tipo: "error", texto: textoDeError(error, "el cliente") });
    }
  }

  return (
    <main>
      <div className="cabecera">
        <h1>Clientes</h1>
        <button className="boton acento" onClick={() => abrirFormulario()}>+ Nuevo cliente</button>
      </div>

      {mensaje && <p className={`mensaje ${mensaje.tipo}`}>{mensaje.texto}</p>}

      {formulario && (
        <ClienteFormulario
          key={formulario.id ?? "nuevo"}
          clienteInicial={formulario}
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
          placeholder="Buscar por RUT, nombre o correo"
        />
        <button type="submit" className="boton">Buscar</button>
      </form>

      {cargando ? (
        <p className="mensaje info">Cargando...</p>
      ) : (
        <ClienteTabla
          clientes={clientes}
          onEditar={abrirFormulario}
          onEliminar={eliminar}
          onCambiarActivo={cambiarActivo}
        />
      )}

      <Paginacion pagina={pagina} total={total} nombre="clientes" onCambiar={setPagina} />
    </main>
  );
}

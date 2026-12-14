import { useState } from "react";

// Formulario para crear o editar un cliente.
// Si recibe un cliente con id, está editando; si no, está creando.
export default function ClienteFormulario({ clienteInicial, errores, guardando, onGuardar, onCancelar }) {
  const [cliente, setCliente] = useState({
    rut: clienteInicial?.rut ?? "",
    nombre: clienteInicial?.nombre ?? "",
    email: clienteInicial?.email ?? "",
    activo: clienteInicial?.activo ?? true,
  });

  const editando = Boolean(clienteInicial?.id);

  function cambiar(evento) {
    const { name, value, type, checked } = evento.target;
    setCliente({ ...cliente, [name]: type === "checkbox" ? checked : value });
  }

  function enviar(evento) {
    evento.preventDefault();
    onGuardar(cliente);
  }

  return (
    <form className="caja formulario" onSubmit={enviar}>
      <h2>{editando ? `Editar cliente: ${clienteInicial.nombre}` : "Nuevo cliente"}</h2>

      {errores?.detail && <p className="mensaje error">{errores.detail}</p>}

      <label>
        RUT
        <input name="rut" value={cliente.rut} onChange={cambiar} placeholder="12345678-9" required />
        {errores?.rut && <small className="error-campo">{errores.rut.join(" ")}</small>}
      </label>

      <label>
        Nombre completo
        <input name="nombre" value={cliente.nombre} onChange={cambiar} required />
        {errores?.nombre && <small className="error-campo">{errores.nombre.join(" ")}</small>}
      </label>

      <label>
        Correo
        <input name="email" type="email" value={cliente.email} onChange={cambiar} required />
        {errores?.email && <small className="error-campo">{errores.email.join(" ")}</small>}
      </label>

      <label className="casilla">
        <input name="activo" type="checkbox" checked={cliente.activo} onChange={cambiar} />
        Activo
      </label>

      <div className="botones">
        <button type="submit" className="boton" disabled={guardando}>
          {guardando ? "Guardando..." : "Guardar"}
        </button>
        <button type="button" className="boton secundario" onClick={onCancelar}>
          Cancelar
        </button>
      </div>
    </form>
  );
}

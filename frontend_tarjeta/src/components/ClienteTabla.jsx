// Tabla con la lista de clientes y sus acciones.
export default function ClienteTabla({ clientes, onEditar, onEliminar, onCambiarActivo }) {
  if (clientes.length === 0) {
    return <p className="mensaje info">No hay clientes para mostrar.</p>;
  }

  return (
    <div className="tabla">
      <table>
        <thead>
          <tr>
            <th>RUT</th>
            <th>Nombre</th>
            <th>Correo</th>
            <th>Activo</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          {clientes.map((cliente) => (
            <tr key={cliente.id}>
              <td>{cliente.rut}</td>
              <td>{cliente.nombre}</td>
              <td>{cliente.email}</td>
              <td>
                <span className={`etiqueta ${cliente.activo ? "si" : "no"}`}>
                  {cliente.activo ? "Sí" : "No"}
                </span>
              </td>
              <td className="acciones">
                <button className="enlace" onClick={() => onEditar(cliente)}>Editar</button>
                <button className="enlace" onClick={() => onCambiarActivo(cliente)}>
                  {cliente.activo ? "Desactivar" : "Activar"}
                </button>
                <button className="enlace peligro" onClick={() => onEliminar(cliente)}>Eliminar</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

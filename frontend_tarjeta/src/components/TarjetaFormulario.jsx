import { useState } from "react";
import { textoDeError } from "../services/api";
import APIServiceClientes from "../services/APIServiceClientes";

// Formulario para crear o editar una tarjeta.
// Al crear hay que elegir el cliente (se busca por RUT o nombre).
export default function TarjetaFormulario({ tarjetaInicial, errores, guardando, onGuardar, onCancelar }) {
  const editando = Boolean(tarjetaInicial?.id);

  const [tarjeta, setTarjeta] = useState({
    cliente: tarjetaInicial?.cliente ?? "",
    numero_enmascarado: tarjetaInicial?.numero_enmascarado ?? "**** **** **** ",
    saldo: tarjetaInicial?.saldo ?? 0,
    estado: tarjetaInicial?.estado ?? "activa",
  });

  // Buscador de clientes (solo al crear)
  const [textoCliente, setTextoCliente] = useState("");
  const [opciones, setOpciones] = useState([]);
  const [errorBusqueda, setErrorBusqueda] = useState(null);

  async function buscarClientes() {
    setErrorBusqueda(null);
    try {
      const datos = await APIServiceClientes.listar(1, textoCliente.trim());
      setOpciones(datos.results);
      if (datos.results.length === 0) setErrorBusqueda("No se encontraron clientes.");
    } catch (error) {
      setErrorBusqueda(textoDeError(error, "clientes"));
    }
  }

  function cambiar(evento) {
    setTarjeta({ ...tarjeta, [evento.target.name]: evento.target.value });
  }

  function enviar(evento) {
    evento.preventDefault();
    onGuardar({ ...tarjeta, saldo: Number(tarjeta.saldo) });
  }

  return (
    <form className="caja formulario" onSubmit={enviar}>
      <h2>{editando ? `Editar tarjeta de ${tarjetaInicial.cliente_nombre}` : "Nueva tarjeta"}</h2>

      {errores?.detail && <p className="mensaje error">{errores.detail}</p>}

      {!editando && (
        <label>
          Cliente
          <div className="fila">
            <input
              value={textoCliente}
              onChange={(e) => setTextoCliente(e.target.value)}
              placeholder="RUT o nombre del cliente"
            />
            <button type="button" className="boton secundario" onClick={buscarClientes}>Buscar</button>
          </div>
          {opciones.length > 0 && (
            <select name="cliente" value={tarjeta.cliente} onChange={cambiar} required>
              <option value="">Elige un cliente…</option>
              {opciones.map((c) => (
                <option key={c.id} value={c.id}>{c.nombre} · {c.rut}</option>
              ))}
            </select>
          )}
          {errorBusqueda && <small className="error-campo">{errorBusqueda}</small>}
          {errores?.cliente && <small className="error-campo">{errores.cliente.join(" ")}</small>}
        </label>
      )}

      <label>
        Número enmascarado
        <input name="numero_enmascarado" value={tarjeta.numero_enmascarado} onChange={cambiar} required />
        {errores?.numero_enmascarado && <small className="error-campo">{errores.numero_enmascarado.join(" ")}</small>}
      </label>

      <label>
        Saldo (CLP)
        <input name="saldo" type="number" step="1" value={tarjeta.saldo} onChange={cambiar} required />
        {errores?.saldo && <small className="error-campo">{errores.saldo.join(" ")}</small>}
      </label>

      <label>
        Estado
        <select name="estado" value={tarjeta.estado} onChange={cambiar}>
          <option value="activa">Activa</option>
          <option value="bloqueada">Bloqueada</option>
          <option value="inactiva">Inactiva</option>
        </select>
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

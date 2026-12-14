import { useEffect, useState } from "react";
import { alExpirarSesion } from "./services/api";
import APIServiceAuth from "./services/APIServiceAuth";
import Clientes from "./components/Clientes";
import Login from "./components/Login";
import Movimientos from "./components/Movimientos";
import Tarjetas from "./components/Tarjetas";
import Tienda from "./components/Tienda";
import "./App.css";

const SECCIONES = [
  { clave: "clientes", titulo: "Clientes" },
  { clave: "tarjetas", titulo: "Tarjetas" },
  { clave: "movimientos", titulo: "Movimientos" },
  { clave: "tienda", titulo: "Comprar en MICRO-STORE" },
];

// App decide qué mostrar: el login (sin sesión) o el sistema (con sesión).
export default function App() {
  const [usuario, setUsuario] = useState(null);
  const [revisando, setRevisando] = useState(true);
  const [aviso, setAviso] = useState(null);
  const [seccion, setSeccion] = useState("clientes");

  useEffect(() => {
    // Si un token vence y no se puede renovar, api.js llama a esta función
    alExpirarSesion(() => {
      setUsuario(null);
      setAviso("Tu sesión expiró. Vuelve a iniciar sesión.");
    });

    // Al abrir la página: si ya hay un token guardado, preguntamos a Django de quién es
    if (APIServiceAuth.haySesion()) {
      cargarUsuario();
    } else {
      setRevisando(false);
    }
  }, []);

  async function cargarUsuario() {
    try {
      setUsuario(await APIServiceAuth.usuarioActual());
      setAviso(null);
    } catch {
      setUsuario(null);
    } finally {
      setRevisando(false);
    }
  }

  async function salir() {
    await APIServiceAuth.cerrarSesion().catch(() => {});
    setUsuario(null);
    setAviso("Cerraste sesión correctamente.");
  }

  if (revisando) return <p className="mensaje info">Cargando...</p>;

  if (!usuario) return <Login onIngreso={cargarUsuario} aviso={aviso} />;

  return (
    <>
      <header className="barra">
        <div className="barra-interior">
          <span className="marca">Sistema <span>Tarjetas</span></span>
          <nav className="menu">
            {SECCIONES.map((s) => (
              <button
                key={s.clave}
                className={seccion === s.clave ? "activo" : ""}
                onClick={() => setSeccion(s.clave)}
              >
                {s.titulo}
              </button>
            ))}
          </nav>
          <span className="sesion">
            {usuario.username} <small>({usuario.rol})</small>
            <button className="boton-sesion" onClick={salir}>Cerrar sesión</button>
          </span>
        </div>
      </header>

      {seccion === "clientes" && <Clientes />}
      {seccion === "tarjetas" && <Tarjetas />}
      {seccion === "movimientos" && <Movimientos />}
      {seccion === "tienda" && <Tienda />}
    </>
  );
}

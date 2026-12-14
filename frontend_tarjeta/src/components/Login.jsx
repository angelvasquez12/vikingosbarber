import { useState } from "react";
import APIServiceAuth from "../services/APIServiceAuth";

// Pantalla de inicio de sesión: pide los tokens JWT a Django (POST /api/v0/auth/login/)
export default function Login({ onIngreso, aviso }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(evento) {
    evento.preventDefault();
    setEnviando(true);
    setError(null);
    try {
      await APIServiceAuth.iniciarSesion(username, password);
      onIngreso();
    } catch (err) {
      if (err.status === 401) {
        setError("Usuario o contraseña incorrectos.");
      } else if (err.status === 429) {
        setError("Demasiados intentos. Espera un minuto y vuelve a intentarlo.");
      } else if (err.status === 0) {
        setError("No se pudo conectar con la API. ¿Está corriendo Django?");
      } else {
        setError("Ocurrió un error en el servidor. Intenta nuevamente más tarde.");
      }
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="login">
      <form className="caja formulario" onSubmit={enviar}>
        <h1>Iniciar sesión</h1>
        <p className="texto-suave">Sistema Tarjetas · API REST con JWT</p>

        {aviso && <p className="mensaje info">{aviso}</p>}
        {error && <p className="mensaje error">{error}</p>}

        <label>
          Usuario
          <input value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" required autoFocus />
        </label>

        <label>
          Contraseña
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
        </label>

        <button type="submit" className="boton" disabled={enviando}>
          {enviando ? "Entrando..." : "Entrar"}
        </button>
      </form>
    </main>
  );
}

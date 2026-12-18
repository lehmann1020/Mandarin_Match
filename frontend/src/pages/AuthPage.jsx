import { useState } from "react";
import { useNavigate, useOutletContext } from "react-router-dom";
import { logIn, register } from "../api";
import { defaultUsername, extractError } from "../utilities";

export default function AuthPage() {
  const navigate = useNavigate();
  const { setUser } = useOutletContext();
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      const user = isRegister ? await register(username, email, password) : await logIn(email, password);
      setUser(user);
      navigate("/");
    } catch (err) {
      setError(extractError(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="mx-auto mt-20 flex max-w-sm flex-col gap-3 p-4">
      <h1 className="text-2xl font-bold">{isRegister ? "Create account" : "Log in"}</h1>
      {error && <p className="text-red-600">{error}</p>}
      {isRegister && (
        <input className="rounded border p-2" aria-label="Username (optional)"
          placeholder={defaultUsername(email) || "Username (optional, defaults to the start of your email)"} value={username}
          onChange={(e) => setUsername(e.target.value)} />
      )}
      <input className="rounded border p-2" type="email" placeholder="Email" value={email}
        onChange={(e) => setEmail(e.target.value)} required />
      <input className="rounded border p-2" type="password" placeholder="Password" value={password}
        onChange={(e) => setPassword(e.target.value)} required />
      <button disabled={busy} className="rounded bg-red-700 p-2 text-white">
        {isRegister ? "Register" : "Log in"}
      </button>
      <button type="button" className="text-sm underline"
        onClick={() => { setIsRegister(!isRegister); setError(""); }}>
        {isRegister ? "Have an account? Log in" : "Need an account? Register"}
      </button>
    </form>
  );
}
import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { updateAccount } from "../api";
import { extractError } from "../utilities";

export default function AccountPage() {
  const { user, setUser } = useOutletContext();
  const [form, setForm] = useState({
    username: user?.username ?? "", email: user?.email ?? "",
    first_name: user?.first_name ?? "", last_name: user?.last_name ?? "", password: "",
  });
  const [message, setMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    const changes = { username: form.username, email: form.email, first_name: form.first_name, last_name: form.last_name };
    if (form.password) changes.password = form.password;        // only send when changing it
    try {
      setUser(await updateAccount(changes));
      setForm({ ...form, password: "" });
      setMessage("Saved.");
    } catch (err) {
      setMessage(extractError(err));
    }
  };

  return (
    <form onSubmit={handleSubmit} className="flex max-w-sm flex-col gap-3">
      <h1 className="text-2xl font-bold">Account</h1>
      <input className="rounded border p-2" value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} />
      <input className="rounded border p-2" placeholder="First name (optional)"
        value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
      <input className="rounded border p-2" placeholder="Last name (optional)"
        value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
      <input className="rounded border p-2" type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
      <input className="rounded border p-2" type="password" placeholder="New password (optional)"
        value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
      <button className="rounded bg-red-700 p-2 text-white">Save</button>
      {message && <p className="text-sm">{message}</p>}
    </form>
  );
}
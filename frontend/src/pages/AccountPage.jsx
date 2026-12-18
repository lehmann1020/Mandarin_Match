import { useState } from "react";
import { Link, useNavigate, useOutletContext } from "react-router-dom";
import { updateAccount } from "../api";
import { defaultUsername, extractError } from "../utilities";

export default function AccountPage() {
  const navigate = useNavigate();
  const { user, setUser } = useOutletContext();
  const [form, setForm] = useState({
    username: user?.username ?? "", email: user?.email ?? "",
    first_name: user?.first_name ?? "", last_name: user?.last_name ?? "", password: "",
  });
  const [message, setMessage] = useState("");

  const update = (field) => (e) => {
    setForm({ ...form, [field]: e.target.value });
    setMessage("");                                             // an old error should not outlive the edit that fixes it
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const changes = { username: form.username, email: form.email, first_name: form.first_name, last_name: form.last_name };
    if (form.password) changes.password = form.password;        // only send when changing it
    try {
      setUser(await updateAccount(changes));
      navigate("/");                                            // saved: back to the home screen
    } catch (err) {
      setMessage(extractError(err));
    }
  };

  return (
    <form onSubmit={handleSubmit} className="flex max-w-sm flex-col gap-3">
      <Link to="/" className="text-sm underline">← Back</Link>
      <h1 className="text-2xl font-bold">Account</h1>
      <label className="flex flex-col gap-1 text-sm">Username (optional, blank uses the start of your email)
        <input className="rounded border p-2" placeholder={defaultUsername(form.email)} value={form.username} onChange={update("username")} />
      </label>
      <label className="flex flex-col gap-1 text-sm">First name (optional)
        <input className="rounded border p-2" value={form.first_name} onChange={update("first_name")} />
      </label>
      <label className="flex flex-col gap-1 text-sm">Last name (optional)
        <input className="rounded border p-2" value={form.last_name} onChange={update("last_name")} />
      </label>
      <label className="flex flex-col gap-1 text-sm">Email
        <input className="rounded border p-2" type="email" value={form.email} onChange={update("email")} />
      </label>
      <label className="flex flex-col gap-1 text-sm">New password (optional)
        <input className="rounded border p-2" type="password" autoComplete="new-password"
          value={form.password} onChange={update("password")} />
      </label>
      <button className="rounded bg-red-700 p-2 text-white">Save</button>
      {message && <p className="text-sm">{message}</p>}
    </form>
  );
}
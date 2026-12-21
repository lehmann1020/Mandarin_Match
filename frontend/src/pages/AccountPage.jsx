import { useState } from "react";
import { Link, useNavigate, useOutletContext } from "react-router-dom";
import { updateAccount } from "../api";
import ChangeEmailModal from "../components/ChangeEmailModal";
import ChangePasswordModal from "../components/ChangePasswordModal";
import DeleteAccountModal from "../components/DeleteAccountModal";
import { defaultUsername, extractError } from "../utilities";

export default function AccountPage() {
  const navigate = useNavigate();
  const { user, setUser } = useOutletContext();
  const [form, setForm] = useState({
    username: user?.username ?? "",
    first_name: user?.first_name ?? "", last_name: user?.last_name ?? "",
  });
  const [message, setMessage] = useState("");
  const [changingEmail, setChangingEmail] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const update = (field) => (e) => {
    setForm({ ...form, [field]: e.target.value });
    setMessage("");                                             // an old error should not outlive the edit that fixes it
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const changes = { username: form.username, first_name: form.first_name, last_name: form.last_name };
    try {
      setUser(await updateAccount(changes));
      navigate("/");                                            // saved: back to the home screen
    } catch (err) {
      setMessage(extractError(err));
    }
  };

  return (
    <>
    <form onSubmit={handleSubmit} className="flex max-w-sm flex-col gap-3">
      <Link to="/" className="text-sm underline">← Back</Link>
      <h1 className="text-2xl font-bold">Account</h1>
      <label className="flex flex-col gap-1 text-sm">Email
        <input className="rounded border bg-gray-100 p-2 text-gray-600" type="email" value={user?.email ?? ""} readOnly />
      </label>
      <label className="flex flex-col gap-1 text-sm">Username
        <input className="rounded border p-2" placeholder={defaultUsername(user?.email ?? "")} value={form.username} onChange={update("username")} />
      </label>
      <label className="flex flex-col gap-1 text-sm">First name (optional)
        <input className="rounded border p-2" value={form.first_name} onChange={update("first_name")} />
      </label>
      <label className="flex flex-col gap-1 text-sm">Last name (optional)
        <input className="rounded border p-2" value={form.last_name} onChange={update("last_name")} />
      </label>
      <button className="rounded bg-red-700 p-2 text-white">Save</button>
      <button type="button" onClick={() => setChangingEmail(true)} className="rounded border p-2">Change email</button>
      <button type="button" onClick={() => setChangingPassword(true)} className="rounded border p-2">Change password</button>
      <button type="button" onClick={() => setDeleting(true)} className="rounded border border-red-700 p-2 text-red-700">Delete account</button>
      {message && <p role="status" className="text-sm">{message}</p>}
    </form>
    {/* outside the form above: forms cannot be nested */}
    {changingEmail && (
      <ChangeEmailModal currentEmail={user?.email} onChanged={(updated) => { setUser(updated); setMessage("Email changed."); }}
        onClose={() => setChangingEmail(false)} />
    )}
    {changingPassword && (
      <ChangePasswordModal onChanged={() => setMessage("Password changed.")} onClose={() => setChangingPassword(false)} />
    )}
    {deleting && (
      <DeleteAccountModal onDeleted={() => { setUser(null); navigate("/auth"); }} onClose={() => setDeleting(false)} />
    )}
    </>
  );
}
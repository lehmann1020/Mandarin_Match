import { useState } from "react";
import { Link, Outlet, useLoaderData, useNavigate } from "react-router-dom";
import { logOut } from "./api";

export default function App() {
  const [user, setUser] = useState(useLoaderData());      // null when logged out
  const navigate = useNavigate();

  const handleLogOut = async () => {
    await logOut();
    setUser(null);
    navigate("/auth");
  };

  return (
    <div className="mx-auto max-w-4xl p-4">
      <nav className="mb-6 flex items-center justify-between border-b pb-3">
        <Link to="/" className="text-lg font-bold">Mandarin Match</Link>
        {user && (
          <div className="flex gap-4 text-sm">
            <Link to="/account" className="underline max-sm:inline-flex max-sm:min-h-11 max-sm:items-center">{user.username}</Link>
            <button onClick={handleLogOut} className="underline max-sm:inline-flex max-sm:min-h-11 max-sm:items-center">Log out</button>
          </div>
        )}
      </nav>
      <Outlet context={{ user, setUser }} />
    </div>
  );
}
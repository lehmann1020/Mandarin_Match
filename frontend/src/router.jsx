import { createBrowserRouter, redirect } from "react-router-dom";
import App from "./App";
import AccountPage from "./pages/AccountPage";
import AuthPage from "./pages/AuthPage";
import CategoriesPage from "./pages/CategoriesPage";
import CategoryDetailPage from "./pages/CategoryDetailPage";
import GamePage from "./pages/GamePage";
import { accountLoader, authLoader, categoriesLoader, categoryLoader, gameLoader, userConfirmation } from "./utilities";

const router = createBrowserRouter([
  {
    path: "/",
    id: "root",
    element: <App />,
    hydrateFallbackElement: <p className="p-6">Loading…</p>,
    loader: userConfirmation,                          // the logged-in user, or null
    children: [
      { index: true, element: <CategoriesPage />, loader: categoriesLoader },
      { path: "categories/:id", element: <CategoryDetailPage />, loader: categoryLoader },
      { path: "categories/:id/play", element: <GamePage />, loader: gameLoader },
      { path: "account", element: <AccountPage />, loader: accountLoader },
      { path: "auth", element: <AuthPage />, loader: authLoader },
      { path: "*", loader: () => redirect("/") },
    ],
  },
]);

export default router;
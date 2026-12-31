import { createRoot } from "react-dom/client";
import "./style.css";
import App from "./App";
import { AuthProvider, ProtectedRoute } from "./Auth";

createRoot(document.getElementById("root")).render(
  <AuthProvider>
    <ProtectedRoute>
      <App />
    </ProtectedRoute>
  </AuthProvider>,
);

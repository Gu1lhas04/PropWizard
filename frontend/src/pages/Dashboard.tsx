import { useEffect } from "react";
import MainContent from "./MainContent";

export default function Dashboard() {
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");

    if (token) {
      localStorage.setItem("token", token);
      window.history.replaceState({}, document.title, "/dashboard");
    }
  }, []);

  return <MainContent />;
}

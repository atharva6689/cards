import "@/App.css";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { Toaster } from "sonner";
import Home from "@/pages/Home";
import RoomPage from "@/pages/RoomPage";
import RulesPage from "@/pages/RulesPage";

function App() {
  return (
    <div className="min-h-screen bg-void text-white font-body">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/join/:code" element={<Home />} />
          <Route path="/room/:code" element={<RoomPage />} />
          <Route path="/rules" element={<RulesPage />} />
        </Routes>
      </BrowserRouter>
      <Toaster
        position="top-center"
        toastOptions={{
          className: "!bg-surface !border-2 !border-pink !text-white !font-bold !rounded-none !shadow-[4px_4px_0px_#EC4899]",
        }}
      />
    </div>
  );
}

export default App;

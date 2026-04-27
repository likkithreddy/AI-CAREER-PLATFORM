import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "sonner";
import Navigation from "./components/shared/Navigation";

// Interview components
import InterviewSetup from "./pages/interview/InterviewSetup";
import InterviewSession from "./pages/interview/InterviewSession";
import InterviewReport from "./pages/interview/InterviewReport";

// Resume components
import Home from "./pages/resume/Home";
import Upload from "./pages/resume/Upload";
import Dashboard from "./pages/resume/Dashboard";
import Recommendations from "./pages/resume/Recommendations";
import Simulation from "./pages/resume/Simulation";

// Providers
import { InterviewProvider } from "./context/InterviewContext";
import { ResultProvider } from "./context/ResultContext";

function App() {
  return (
    <InterviewProvider>
      <ResultProvider>
        <BrowserRouter>
          <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
            <Navigation />
            <Routes>
              {/* Resume Routes */}
              <Route path="/" element={<Home />} />
              <Route path="/resume" element={<Navigate to="/" />} />
              <Route path="/resume/upload" element={<Upload />} />
              <Route path="/resume/dashboard" element={<Dashboard />} />
              <Route path="/resume/recommendations" element={<Recommendations />} />
              <Route path="/resume/simulation" element={<Simulation />} />

              {/* Interview Routes */}
              <Route path="/interview" element={<InterviewSetup />} />
              <Route path="/interview/session" element={<InterviewSession />} />
              <Route path="/interview/report" element={<InterviewReport />} />

              {/* Fallback */}
              <Route path="*" element={<Navigate to="/" />} />
            </Routes>

            <Toaster
              position="top-right"
              richColors
              theme="light"
              toastOptions={{
                classNames: {
                  toast: "bg-white shadow-lg rounded-lg",
                  success: "bg-green-50 border border-green-200",
                  error: "bg-red-50 border border-red-200",
                  info: "bg-blue-50 border border-blue-200",
                },
              }}
            />
          </div>
        </BrowserRouter>
      </ResultProvider>
    </InterviewProvider>
  );
}

export default App;

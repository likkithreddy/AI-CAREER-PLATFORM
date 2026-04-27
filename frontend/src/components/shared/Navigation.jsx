import React from "react";
import { Link, useLocation } from "react-router-dom";
import { Menu, X, Briefcase, FileText } from "lucide-react";
import { useState } from "react";

export default function Navigation() {
  const [isOpen, setIsOpen] = useState(false);
  const location = useLocation();

  const isInterviewPath = location.pathname.startsWith("/interview");
  const isResumePath = location.pathname.startsWith("/resume") || location.pathname === "/";

  return (
    <nav className="bg-white shadow-md sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo */}
          <Link to="/" className="flex items-center space-x-2 font-bold text-xl text-blue-600">
            <span>🎯 AI Career Platform</span>
          </Link>

          {/* Desktop Navigation */}
          <div className="hidden md:flex items-center space-x-8">
            {/* Resume Section */}
            <div className="flex items-center space-x-3">
              <FileText className="w-4 h-4 text-purple-600" />
              <Link
                to="/"
                className={`px-3 py-2 rounded-md text-sm font-medium transition ${
                  isResumePath && !isInterviewPath
                    ? "bg-purple-100 text-purple-900"
                    : "text-gray-700 hover:bg-gray-100"
                }`}
              >
                Resume Analyzer
              </Link>
            </div>

            {/* Interview Section */}
            <div className="flex items-center space-x-3">
              <Briefcase className="w-4 h-4 text-blue-600" />
              <Link
                to="/interview"
                className={`px-3 py-2 rounded-md text-sm font-medium transition ${
                  isInterviewPath
                    ? "bg-blue-100 text-blue-900"
                    : "text-gray-700 hover:bg-gray-100"
                }`}
              >
                AI Interview
              </Link>
            </div>
          </div>

          {/* Mobile Menu Button */}
          <button
            onClick={() => setIsOpen(!isOpen)}
            className="md:hidden inline-flex items-center justify-center p-2 rounded-md text-gray-700"
          >
            {isOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>

        {/* Mobile Navigation */}
        {isOpen && (
          <div className="md:hidden pb-4 space-y-2">
            <Link
              to="/"
              className={`block px-3 py-2 rounded-md text-base font-medium ${
                isResumePath && !isInterviewPath
                  ? "bg-purple-100 text-purple-900"
                  : "text-gray-700 hover:bg-gray-100"
              }`}
              onClick={() => setIsOpen(false)}
            >
              Resume Analyzer
            </Link>
            <Link
              to="/interview"
              className={`block px-3 py-2 rounded-md text-base font-medium ${
                isInterviewPath
                  ? "bg-blue-100 text-blue-900"
                  : "text-gray-700 hover:bg-gray-100"
              }`}
              onClick={() => setIsOpen(false)}
            >
              AI Interview
            </Link>
          </div>
        )}
      </div>
    </nav>
  );
}

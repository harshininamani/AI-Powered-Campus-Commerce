import { createContext, useContext, useEffect, useState } from "react";
import { apiRequest, getToken, setToken } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [student, setStudent] = useState(null);
  const [loading, setLoading] = useState(true);

  async function refreshStudent() {
    if (!getToken()) {
      setStudent(null);
      setLoading(false);
      return;
    }
    try {
      const res = await apiRequest("/api/auth/me");
      setStudent(res.student);
    } catch {
      setToken("");
      setStudent(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refreshStudent();
  }, []);

  async function login(studentId, password, role) {
    const res = await apiRequest("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ student_id: studentId, password, ...(role ? { role } : {}) }),
    });
    setToken(res.access_token);
    setStudent(res.student);
    return res.student;
  }

  async function register(payload) {
    const res = await apiRequest("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setToken(res.access_token);
    setStudent(res.student);
    return res;
  }

  function completeTokenSession(accessToken, studentObj) {
    setToken(accessToken);
    setStudent(studentObj);
  }

  function logout() {
    apiRequest("/api/auth/logout", { method: "POST" }).catch(() => {});
    setToken("");
    setStudent(null);
  }

  return (
    <AuthContext.Provider
      value={{ student, setStudent, loading, login, register, logout, refreshStudent, completeTokenSession }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}

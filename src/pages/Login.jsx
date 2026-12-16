import { useState } from "react";
import { useNavigate } from "react-router-dom";
import logo from "../assets/logo.png";
import "./login.css";

const emailKey = "dharohar.demo.email";

function rememberedEmail() {
  try {
    return localStorage.getItem(emailKey) || "";
  } catch {
    return "";
  }
}

export default function Login() {
  const navigate = useNavigate();
  const [email] = useState(rememberedEmail);
  const [visible, setVisible] = useState(false);
  const [help, setHelp] = useState(false);

  function signIn(event) {
    event.preventDefault();
    const fields = event.currentTarget.elements;
    try {
      if (fields.remember.checked) localStorage.setItem(emailKey, fields.email.value);
      else localStorage.removeItem(emailKey);
    } catch {
      // Demo sign-in also works when browser storage is disabled.
    }
    try {
      sessionStorage.setItem("dharohar.showWelcome","1");
    }
    catch{
        
    }
    
    navigate("/classes");
  }

  return (
    <main className="login-page">
      <section className="login-card" aria-labelledby="welcome">
        <img className="login-logo" src={logo} alt="" />
        <form onSubmit={signIn}>
          <h1 id="welcome">Welcome back</h1>
          <p className="login-subtitle">Sign in to IITJ Dharohar</p>
          <label className="login-label" htmlFor="email">Email</label>
          <input id="email" name="email" type="email" autoComplete="username"
            defaultValue={email} placeholder="Enter your email" required />
          <label className="login-label" htmlFor="password">Password</label>
          <div className="login-password">
            <input id="password" type={visible ? "text" : "password"}
              autoComplete="off" placeholder="Enter a demo password" required />
            <button type="button" aria-controls="password" onClick={() => setVisible(!visible)}>
              {visible ? "Hide" : "Show"}
            </button>
          </div>
          <div className="login-options">
            <label><input type="checkbox" name="remember" defaultChecked={!!email} /> Remember me</label>
            <button type="button" aria-expanded={help} onClick={() => setHelp(!help)}>
              Forgot password?
            </button>
          </div>
          {help && <p role="status">This is a demo. Use any sample email and a made-up password. No reset is needed.</p>}
          <button className="login-submit" type="submit">Sign in</button>
          <footer>Indian Institute of Technology Jodhpur</footer>
        </form>
      </section>
    </main>
  );
}

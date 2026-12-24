import { NavLink, Outlet } from "react-router-dom";

const links = [
  { to: "/", label: "Overview", end: true },
  { to: "/generate", label: "Generator" },
  { to: "/check", label: "Domain Checker" },
  { to: "/variants", label: "Variants" },
  { to: "/sources", label: "Sources" },
  { to: "/stats", label: "Stats" },
];

export function Layout() {
  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <header className="site-header">
        <div className="container header-inner">
          <NavLink to="/" className="brand" aria-label="Blackhole Web home">
            <span className="brand-mark" aria-hidden="true">
              BH
            </span>
            <span>Blackhole Web</span>
          </NavLink>
          <nav aria-label="Primary">
            <ul className="nav-list">
              {links.map((link) => (
                <li key={link.to}>
                  <NavLink
                    to={link.to}
                    end={link.end}
                    className={({ isActive }) =>
                      isActive ? "nav-link nav-link-active" : "nav-link"
                    }
                  >
                    {link.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        </div>
      </header>
      <main id="main-content" className="container main-content" tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <div className="container">
          <p>
            Read-only explorer for the blackhole blocklist. Generation uses the
            existing Python generator in an isolated temporary workspace; the
            CLI and repository artifacts stay unchanged.
          </p>
        </div>
      </footer>
    </div>
  );
}

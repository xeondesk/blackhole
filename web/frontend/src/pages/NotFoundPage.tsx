import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <section className="page">
      <div className="state-card state-empty">
        <h1>Page not found</h1>
        <p>The page you requested does not exist.</p>
        <Link className="button" to="/">
          Back to overview
        </Link>
      </div>
    </section>
  );
}

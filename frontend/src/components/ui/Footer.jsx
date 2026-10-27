import { Link } from 'react-router-dom';

function Footer() {
  return (
    <footer className="px-4 py-4 text-center text-xs text-gray-500 border-t border-slate-800/80 mt-6">
      <p className="mb-2">
        <Link to="/northern-lights" className="hover:text-gray-300 underline">
          Northern lights: stories &amp; science
        </Link>
        <span className="mx-2">&middot;</span>
        <Link to="/how-it-works" className="hover:text-gray-300 underline">
          How our aurora forecast works
        </Link>
      </p>
      <p>
        <Link to="/privacy" className="hover:text-gray-300 underline">
          Privacy
        </Link>
        <span className="mx-2">&middot;</span>
        <Link to="/terms" className="hover:text-gray-300 underline">
          Terms
        </Link>
        <span className="mx-2">&middot;</span>
        <Link to="/contact" className="hover:text-gray-300 underline">
          Contact
        </Link>
      </p>
      <p className="mt-1">&copy; {new Date().getFullYear()} Aurora Finder</p>
    </footer>
  );
}

export default Footer;

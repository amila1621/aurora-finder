import { Link } from 'react-router-dom';

const LINKS = [
  ['/northern-lights', 'Northern lights: stories and science'],
  ['/how-it-works', 'How our aurora forecast works'],
  ['/pricing', 'Passes'],
  ['/privacy', 'Privacy'],
  ['/terms', 'Terms'],
  ['/contact', 'Contact'],
];

function Footer() {
  return (
    <footer className="mx-auto flex w-full max-w-[1440px] flex-wrap items-center gap-x-6 px-4 py-6 text-sm text-mute md:px-8">
      {LINKS.map(([to, label]) => (
        <Link key={to} to={to} className="inline-flex min-h-[40px] items-center underline underline-offset-2 hover:text-ink">
          {label}
        </Link>
      ))}
      <p>&copy; {new Date().getFullYear()} Aurora Finder</p>
    </footer>
  );
}

export default Footer;

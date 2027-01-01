import { useEffect } from 'react';
import type { ReactNode } from 'react';
import { useRoute } from './lib/router';
import { Footer, MissingPanel, TopBar } from './components/Shell';
import { Landing } from './screens/Landing';
import { Playbook } from './screens/Playbook';
import { GhostRound } from './screens/GhostRound';
import { Counter } from './screens/Counter';
import { SelfScout } from './screens/SelfScout';
import { ScoutCardPrint } from './screens/ScoutCard';

export default function App() {
  const route = useRoute();
  useEffect(() => {
    const titles: Record<string, string> = {
      landing: 'GHOSTLINE — Play their setup before they do.',
      playbook: 'Playbook — GHOSTLINE',
      ghost: 'Ghost Round — GHOSTLINE',
      counter: 'Counter-Strat Compiler — GHOSTLINE',
      selfscout: 'Self-Scout Mirror — GHOSTLINE',
      card: 'Scout Card — GHOSTLINE',
      notfound: 'Not found — GHOSTLINE',
    };
    document.title = titles[route.name] ?? titles.landing;
  }, [route.name, route.slug, route.map]);
  let content: ReactNode;
  switch (route.name) {
    case 'landing':
      content = <Landing />;
      break;
    case 'playbook':
      content = <Playbook slug={route.slug!} map={route.map!} />;
      break;
    case 'ghost':
      content = <GhostRound slug={route.slug!} map={route.map!} setup={route.setup!} />;
      break;
    case 'counter':
      content = <Counter slug={route.slug!} map={route.map!} />;
      break;
    case 'selfscout':
      content = <SelfScout />;
      break;
    case 'card':
      content = <ScoutCardPrint slug={route.slug!} map={route.map!} />;
      break;
    default:
      content = (
        <MissingPanel
          title="This route is not on the map"
          body={`“${route.path}” does not match any GHOSTLINE screen. Pick an opponent to start.`}
        />
      );
  }
  return (
    <div className={`app app--${route.name}`}>
      <TopBar routeName={route.name} />
      <main className="app-main">{content}</main>
      <Footer />
    </div>
  );
}

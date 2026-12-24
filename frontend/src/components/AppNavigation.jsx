import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  Anchor,
  BookOpen,
  Bell,
  Bot,
  Code2,
  Cpu,
  Database,
  FileCode2,
  FlaskConical,
  FolderKanban,
  GitBranch,
  Home,
  KeyRound,
  Layers,
  Plug,
  Rocket,
  Search,
  Server,
  Settings,
  Sparkles,
  Table,
  Users,
  Workflow,
  Star,
} from "lucide-react";

export const NAV_SECTIONS = [
  {
    label: "Platform",
    items: [
      { id: "homepage", label: "Homepage", icon: Home },
      { id: "notifications", label: "Notifications", icon: Bell },
      { id: "projects", label: "Projects", icon: FolderKanban },
      { id: "platform-settings", label: "Platform Settings", icon: Settings },
      { id: "deployed-workflows", label: "Deployed Workflows", icon: Rocket },
    ],
  },
  {
    label: "Foresight",
    items: [
      { id: "studio", label: "Studio", icon: GitBranch },
      { id: "datasources", label: "Datasources", icon: Database },
      { id: "datasinks", label: "Datasinks", icon: Anchor },
      { id: "featurestores", label: "Featurestores", icon: Layers },
      { id: "datasets", label: "Datasets", icon: Table },
      { id: "experiments", label: "Experiments", icon: FlaskConical },
      { id: "models", label: "Models", icon: Cpu },
      { id: "servings", label: "Servings", icon: Server },
      { id: "search-features", label: "Search Features", icon: Search },
    ],
  },
  {
    label: "Orchestrate",
    items: [
      { id: "workflows", label: "Workflows", icon: Workflow },
      { id: "agents", label: "Agents", icon: Bot },
      { id: "llms", label: "LLMs", icon: Sparkles },
      { id: "deployments", label: "Deployments", icon: Plug },
      { id: "mcp-registry", label: "MCP Registry", icon: Cpu },
      { id: "openapi-registry", label: "OpenAPI Registry", icon: FileCode2 },
      { id: "identity-registry", label: "Identity Registry", icon: KeyRound },
      { id: "function-registry", label: "Function Registry", icon: Code2 },
      { id: "knowledge-bases", label: "Knowledge Bases", icon: BookOpen },
      { id: "metrics", label: "Metrics", icon: Activity },
    ],
  },
  {
    label: "Other",
    items: [{ id: "members", label: "Members", icon: Users }],
  },
];

export const NAV_ITEMS = NAV_SECTIONS.flatMap((section) =>
  section.items.map((item) => ({ ...item, section: section.label })),
);

const ROUTE_DESCRIPTIONS = {
  studio: "Build data and machine-learning pipelines",
  workflows: "Design, run, and monitor workflows",
  agents: "Create and manage AI agents",
};

function routeResource(route) {
  const item = NAV_ITEMS.find((entry) => entry.id === route);
  return item
    ? { id: `route:${item.id}`, label: item.label, route: item.id }
    : null;
}

export function useStoredList(key) {
  const [items, setItems] = useState(() => {
    try {
      const storage =
        typeof window !== "undefined" ? window.localStorage : null;
      if (!storage) return [];
      const stored = JSON.parse(storage.getItem(key) || "[]");
      return Array.isArray(stored) ? stored : [];
    } catch (error) {
      console.warn(`Could not read saved ${key}.`, error);
      return [];
    }
  });

  useEffect(() => {
    try {
      const storage =
        typeof window !== "undefined" ? window.localStorage : null;
      if (!storage) return;
      storage.setItem(key, JSON.stringify(items));
    } catch (error) {
      console.error(`Could not save ${key}.`, error);
    }
  }, [items, key]);

  return [items, setItems];
}

export function GlobalSearch({ projects, onNavigate, onSelectProject }) {
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef(null);
  const containerRef = useRef(null);

  const results = useMemo(() => {
    const term = query.trim().toLocaleLowerCase();
    const routeResults = NAV_ITEMS.map((item) => ({
      id: `route:${item.id}`,
      label: item.label,
      detail: item.section,
      route: item.id,
      kind: "route",
    }));
    const projectResults = projects.map((project) => ({
      id: `project:${project.id}`,
      label: project.name,
      detail: "Project",
      project,
      route: "projects",
      kind: "project",
    }));

    return [...routeResults, ...projectResults]
      .filter(
        (item) =>
          !term ||
          item.label.toLocaleLowerCase().includes(term) ||
          item.detail.toLocaleLowerCase().includes(term),
      )
      .slice(0, 8);
  }, [projects, query]);

  useEffect(() => {
    const handleShortcut = (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setOpen(true);
        inputRef.current?.focus();
      }
      if (event.key === "Escape" && open) {
        setOpen(false);
        inputRef.current?.blur();
      }
    };
    window.addEventListener("keydown", handleShortcut);
    return () => window.removeEventListener("keydown", handleShortcut);
  }, [open]);

  const selectResult = (item) => {
    if (item.kind === "project") {
      onSelectProject(item.project);
    } else {
      onNavigate(item.route);
    }
    setOpen(false);
    setQuery("");
    inputRef.current?.blur();
  };

  const handleKeyDown = (event) => {
    if (!results.length) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((index) => (index + 1) % results.length);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) => (index - 1 + results.length) % results.length);
    } else if (event.key === "Enter") {
      event.preventDefault();
      selectResult(results[activeIndex] || results[0]);
    }
  };

  return (
    <div
      className="global-search"
      ref={containerRef}
      onBlur={(event) => {
        if (!containerRef.current?.contains(event.relatedTarget)) {
          setOpen(false);
        }
      }}
    >
      <label className="sr-only" htmlFor="global-search">
        Search platform pages and projects
      </label>
      <Search aria-hidden="true" className="global-search__icon" />
      <input
        ref={inputRef}
        id="global-search"
        type="search"
        role="combobox"
        aria-autocomplete="list"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-keyshortcuts="Control+K Meta+K"
        aria-describedby="global-search-shortcut"
        aria-controls={open ? "global-search-results" : undefined}
        aria-activedescendant={
          open && results[activeIndex]
            ? `global-search-option-${activeIndex}`
            : undefined
        }
        placeholder="Search platform pages and projects"
        value={query}
        onChange={(event) => {
          setQuery(event.target.value);
          setActiveIndex(0);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onKeyDown={handleKeyDown}
      />
      <kbd id="global-search-shortcut" className="global-search__hint">
        Ctrl / ⌘ K
      </kbd>
      {open && (
        <div className="global-search__results">
          {results.length > 0 ? (
            <ul
              id="global-search-results"
              role="listbox"
              aria-label="Search results"
            >
              {results.map((item, index) => (
                <li key={item.id} role="presentation">
                  <button
                    id={`global-search-option-${index}`}
                    role="option"
                    aria-selected={activeIndex === index}
                    type="button"
                    className="global-search__result"
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={() => selectResult(item)}
                  >
                    <span>{item.label}</span>
                    <span className="global-search__detail">{item.detail}</span>
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p
              id="global-search-results"
              className="global-search__empty"
              role="status"
            >
              No matching platform pages or projects.
            </p>
          )}
          <p className="global-search__footer">
            Use ↑ ↓ to navigate · Enter to open · Esc to close
          </p>
        </div>
      )}
    </div>
  );
}

export function Breadcrumbs({ activeRoute, onNavigate }) {
  const item = NAV_ITEMS.find((entry) => entry.id === activeRoute);
  const current = item || { id: activeRoute, label: activeRoute };
  return (
    <nav aria-label="Breadcrumb" className="breadcrumbs">
      <ol>
        <li>
          {current.id === "homepage" ? (
            <span aria-current="page">Home</span>
          ) : (
            <button type="button" onClick={() => onNavigate("homepage")}>
              Home
            </button>
          )}
        </li>
        {item && item.id !== "homepage" && (
          <li>
            <span aria-hidden="true">/</span>
            <span>{item.section}</span>
          </li>
        )}
        {current.id !== "homepage" && (
          <li aria-current="page">
            <span aria-hidden="true">/</span>
            <span>{current.label}</span>
          </li>
        )}
      </ol>
    </nav>
  );
}

export function RouteShortcut({ route, onNavigate, className = "" }) {
  const item = routeResource(route);
  if (!item) return null;
  const metadata = NAV_ITEMS.find((entry) => entry.id === route);
  const Icon = metadata.icon;
  return (
    <button
      type="button"
      className={`route-shortcut ${className}`}
      onClick={() => onNavigate(route)}
    >
      <Icon aria-hidden="true" className="route-shortcut__icon" />
      <span className="route-shortcut__copy">
        <span className="route-shortcut__title">{metadata.label}</span>
        <span className="route-shortcut__description">
          {ROUTE_DESCRIPTIONS[route] || `Open ${metadata.label}`}
        </span>
      </span>
      <span aria-hidden="true" className="route-shortcut__arrow">
        →
      </span>
    </button>
  );
}

export function FavoriteToggle({ resource, favorites, onToggle }) {
  const isFavorite = favorites.some((item) => item.id === resource.id);
  return (
    <button
      type="button"
      className="favorite-toggle"
      aria-pressed={isFavorite}
      aria-label={`${isFavorite ? "Remove" : "Add"} ${resource.label} ${
        isFavorite ? "from" : "to"
      } favorites`}
      onClick={() => onToggle(resource)}
    >
      <Star aria-hidden="true" fill={isFavorite ? "currentColor" : "none"} />
    </button>
  );
}

export function ResourceQuickAccess({
  favorites,
  recent,
  onNavigate,
  onToggleFavorite,
}) {
  const resources = (items) =>
    items.map((item) => (
      <span className="quick-access__resource" key={item.id}>
        <button
          type="button"
          className="quick-access__link"
          onClick={() => onNavigate(item)}
        >
          {item.label}
        </button>
        {onToggleFavorite && (
          <button
            type="button"
            className="quick-access__remove"
            aria-label={`Remove ${item.label} from favorites`}
            onClick={() => onToggleFavorite(item)}
          >
            ×
          </button>
        )}
      </span>
    ));

  return (
    <div
      className="quick-access"
      role="region"
      aria-label="Saved and recent resources"
    >
      <section className="quick-access__group" aria-label="Favorites">
        <strong>Favorites</strong>
        {favorites.length > 0 ? (
          <div className="quick-access__items">{resources(favorites)}</div>
        ) : (
          <span className="quick-access__empty">
            Use the star beside a page or project to save it here.
          </span>
        )}
      </section>
      <section className="quick-access__group" aria-label="Recent resources">
        <strong>Recent</strong>
        {recent.length > 0 ? (
          <div className="quick-access__items">
            {recent.map((item) => (
              <button
                type="button"
                className="quick-access__link"
                key={item.id}
                onClick={() => onNavigate(item)}
              >
                {item.label}
              </button>
            ))}
          </div>
        ) : (
          <span className="quick-access__empty">
            Pages and projects you visit will appear here.
          </span>
        )}
      </section>
    </div>
  );
}

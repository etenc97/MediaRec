import { useCallback, useEffect, useRef, useState } from 'react';
import { api, type Domain, type Item } from '../api/client';

interface SearchBoxProps {
  domain: Domain;
  onSearch: (q: string) => void;
  placeholder?: string;
  disabled?: boolean;
}

const DEBOUNCE_MS = 300;
const MAX_SUGGESTIONS = 5;

export function SearchBox({
  domain,
  onSearch,
  placeholder = 'Search...',
  disabled,
}: SearchBoxProps) {
  const [q, setQ] = useState('');
  const [suggestions, setSuggestions] = useState<Item[]>([]);
  const [suggestLoading, setSuggestLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const reqSeq = useRef(0);
  const blurCloseRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearBlurClose = useCallback(() => {
    if (blurCloseRef.current) {
      clearTimeout(blurCloseRef.current);
      blurCloseRef.current = null;
    }
  }, []);

  useEffect(() => {
    setQ('');
    setSuggestions([]);
    setOpen(false);
    setSuggestLoading(false);
  }, [domain]);

  useEffect(() => {
    if (debounceRef.current) {
      clearTimeout(debounceRef.current);
      debounceRef.current = null;
    }

    const trimmed = q.trim();
    if (!trimmed) {
      setSuggestions([]);
      setOpen(false);
      setSuggestLoading(false);
      return;
    }

    debounceRef.current = setTimeout(async () => {
      const seq = ++reqSeq.current;
      setSuggestions([]);
      setSuggestLoading(true);
      setOpen(true);
      try {
        const items = await api.searchItems(domain, trimmed);
        if (seq !== reqSeq.current) return;
        const top = items.slice(0, MAX_SUGGESTIONS);
        setSuggestions(top);
        setOpen(top.length > 0);
      } catch {
        if (seq !== reqSeq.current) return;
        setSuggestions([]);
        setOpen(false);
      } finally {
        if (seq === reqSeq.current) setSuggestLoading(false);
      }
    }, DEBOUNCE_MS);

    return () => {
      if (debounceRef.current) {
        clearTimeout(debounceRef.current);
        debounceRef.current = null;
      }
    };
  }, [q, domain]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    clearBlurClose();
    setOpen(false);
    onSearch(q.trim());
  };

  const pickSuggestion = (item: Item) => {
    clearBlurClose();
    setQ(item.title);
    setOpen(false);
    onSearch(item.title.trim());
  };

  const handleInputBlur = () => {
    blurCloseRef.current = setTimeout(() => setOpen(false), 200);
  };

  const handleInputFocus = () => {
    clearBlurClose();
    if (suggestions.length > 0 || suggestLoading) setOpen(true);
  };

  const showDropdown = open && q.trim().length > 0 && (suggestLoading || suggestions.length > 0);

  return (
    <div className="search-autocomplete">
      <form className="search-box" onSubmit={handleSubmit}>
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          onBlur={handleInputBlur}
          onFocus={handleInputFocus}
          placeholder={placeholder}
          disabled={disabled}
          aria-label="Search"
          aria-expanded={showDropdown}
          aria-controls="search-suggestions"
          autoComplete="off"
        />
        <button type="submit" disabled={disabled}>
          Search
        </button>
      </form>
      {showDropdown && (
        <ul
          id="search-suggestions"
          className="suggest-dropdown"
          role="listbox"
          aria-label="Search suggestions"
        >
          {suggestLoading && suggestions.length === 0 && (
            <li className="suggest-loading" role="status">
              Loading…
            </li>
          )}
          {suggestions.map((item) => (
            <li key={item.id} role="presentation">
              <button
                type="button"
                role="option"
                className="suggest-item"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => pickSuggestion(item)}
              >
                {item.title}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

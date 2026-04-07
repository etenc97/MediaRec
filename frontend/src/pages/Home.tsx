import { useCallback, useEffect, useMemo, useState } from 'react';
import { api, type Domain, type Item, type RecommendMode } from '../api/client';
import { DomainSelector } from '../components/DomainSelector';
import { ItemCard } from '../components/ItemCard';
import { RecommendModeSelector } from '../components/RecommendModeSelector';
import { RecommendationsList } from '../components/RecommendationsList';
import { SearchBox } from '../components/SearchBox';

export function Home() {
  const [domains, setDomains] = useState<{ id: Domain; label: string }[]>([]);
  const [domain, setDomain] = useState<Domain>('games');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<Item[]>([]);
  const [recommendations, setRecommendations] = useState<Item[]>([]);
  /** Ordered list of liked items (no duplicates by id) */
  const [likedItems, setLikedItems] = useState<Item[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [recommendLoading, setRecommendLoading] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [recommendError, setRecommendError] = useState<string | null>(null);
  const [domainsError, setDomainsError] = useState<string | null>(null);
  const [recommendMode, setRecommendMode] = useState<RecommendMode>('popular');

  const likedIds = useMemo(() => new Set(likedItems.map((i) => i.id)), [likedItems]);

  const fetchDomains = useCallback(async () => {
    try {
      setDomainsError(null);
      const data = await api.getDomains();
      setDomains(data);
      if (data.length) {
        setDomain((d) => (data.some((x) => x.id === d) ? d : data[0].id));
      }
    } catch (e) {
      setDomainsError(e instanceof Error ? e.message : 'Failed to load domains');
    }
  }, []);

  useEffect(() => {
    fetchDomains();
  }, [fetchDomains]);

  const handleSearch = useCallback(async (q: string) => {
    setSearchQuery(q);
    setSearchLoading(true);
    setSearchError(null);
    try {
      const items = await api.searchItems(domain, q);
      setSearchResults(items);
    } catch (e) {
      setSearchError(e instanceof Error ? e.message : 'Search failed');
      setSearchResults([]);
    } finally {
      setSearchLoading(false);
    }
  }, [domain]);

  const handleRemoveLiked = useCallback((itemId: string) => {
    setLikedItems((prev) => prev.filter((i) => i.id !== itemId));
  }, []);

  const handleLike = useCallback(async (item: Item) => {
    let added = false;
    setLikedItems((prev) => {
      if (prev.some((i) => i.id === item.id)) return prev;
      added = true;
      return [...prev, item];
    });
    if (!added) return;
    try {
      await api.like({ item_id: item.id, domain: item.domain });
    } catch {
      setLikedItems((prev) => prev.filter((i) => i.id !== item.id));
    }
  }, []);

  const handleRecommend = useCallback(async () => {
    setRecommendLoading(true);
    setRecommendError(null);
    try {
      const items = await api.recommend({
        domain,
        likedItemIds: likedItems.map((i) => i.id),
        k: 10,
        mode: recommendMode,
      });
      setRecommendations(items);
    } catch (e) {
      setRecommendError(e instanceof Error ? e.message : 'Recommendations failed');
      setRecommendations([]);
    } finally {
      setRecommendLoading(false);
    }
  }, [domain, likedItems, recommendMode]);

  const busySearch = searchLoading;
  const busyRecommend = recommendLoading;

  return (
    <div className="home">
      <header>
        <h1>MediaRec</h1>
        <p className="tagline">Search, like titles, then get personalized picks</p>
      </header>

      {domainsError && (
        <div className="error" role="alert">
          {domainsError}
        </div>
      )}

      <section className="controls">
        <DomainSelector
          domains={domains}
          value={domain}
          onChange={(d) => {
            setDomain(d);
            setSearchResults([]);
            setRecommendations([]);
            setLikedItems([]);
            setSearchError(null);
            setRecommendError(null);
          }}
        />
        <SearchBox
          domain={domain}
          onSearch={handleSearch}
          placeholder={`Search titles in ${domain}…`}
          disabled={busySearch}
        />
      </section>

      {searchError && (
        <div className="error" role="alert">
          {searchError}
        </div>
      )}

      {searchLoading && <p className="loading">Searching…</p>}

      <section className="search-results">
        <h2>Search results</h2>
        {searchResults.length > 0 ? (
          <ul className="results-list">
            {searchResults.map((item) => (
              <li key={item.id}>
                <ItemCard
                  item={item}
                  onLike={handleLike}
                  liked={likedIds.has(item.id)}
                />
              </li>
            ))}
          </ul>
        ) : (
          searchQuery === '' &&
          !searchLoading && (
            <p className="hint">Enter a search term and click Search.</p>
          )
        )}
        {searchQuery !== '' && !searchLoading && searchResults.length === 0 && !searchError && (
          <p className="hint">No results for that query.</p>
        )}
      </section>

      <section className="liked-section">
        <h2>Your likes</h2>
        {likedItems.length === 0 ? (
          <p className="hint">
            Use Like on search results to build your taste profile. Remove any title with × if you
            change your mind.
          </p>
        ) : (
          <ul className="liked-list">
            {likedItems.map((item) => (
              <li key={item.id} className="liked-chip">
                <span className="liked-title">{item.title}</span>
                <button
                  type="button"
                  className="liked-remove"
                  onClick={() => handleRemoveLiked(item.id)}
                  aria-label={`Remove ${item.title} from likes`}
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="recommend-section">
        <h2>Recommendations</h2>
        <p className="recommend-intro hint">
          Choose ranking style, then get suggestions based on your likes (or popular titles if you
          have not liked anything yet).
        </p>
        {recommendError && (
          <div className="error" role="alert">
            {recommendError}
          </div>
        )}
        <RecommendModeSelector
          value={recommendMode}
          onChange={setRecommendMode}
          disabled={busyRecommend}
        />
        <button
          type="button"
          onClick={handleRecommend}
          disabled={busyRecommend}
          className="recommend-btn"
        >
          Get recommendations from your likes
        </button>
        {recommendLoading && <p className="loading">Getting recommendations…</p>}
        <RecommendationsList items={recommendations} />
      </section>
    </div>
  );
}

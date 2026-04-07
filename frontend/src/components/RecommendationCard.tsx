import type { Domain } from '../api/client';

export interface RecommendationItem {
  id: string;
  title: string;
  domain: Domain;
  genres: string[];
  reason?: string | null;
}

interface RecommendationCardProps {
  item: RecommendationItem;
}

export function RecommendationCard({ item }: RecommendationCardProps) {
  return (
    <article className="recommendation-card">
      <h3>{item.title}</h3>
      <p className="meta domain-line">
        <span className="label">Domain:</span> {item.domain}
      </p>
      {item.genres.length > 0 && (
        <p className="meta">
          <span className="label">Genres:</span> {item.genres.join(', ')}
        </p>
      )}
      {item.reason != null && item.reason !== '' && (
        <p className="reason" role="note">
          <span className="label">Why:</span> {item.reason}
        </p>
      )}
    </article>
  );
}

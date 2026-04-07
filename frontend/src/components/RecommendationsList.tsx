import type { Item } from '../api/client';
import { RecommendationCard } from './RecommendationCard';

interface RecommendationsListProps {
  items: Item[];
}

export function RecommendationsList({ items }: RecommendationsListProps) {
  if (items.length === 0) {
    return (
      <p className="recommendations-empty">
        No recommendations yet. Click the button above—use your likes for personalized picks, or
        an empty list for what is popular in this category.
      </p>
    );
  }

  return (
    <ul className="recommendations-list">
      {items.map((item) => (
        <li key={item.id}>
          <RecommendationCard item={item} />
        </li>
      ))}
    </ul>
  );
}

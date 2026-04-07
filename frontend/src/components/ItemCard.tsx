import type { Item } from '../api/client';

interface ItemCardProps {
  item: Item;
  onLike: (item: Item) => void;
  liked?: boolean;
}

export function ItemCard({ item, onLike, liked }: ItemCardProps) {
  return (
    <article className="item-card">
      <h3>{item.title}</h3>
      {item.genres.length > 0 && (
        <p className="meta">
          <span className="label">Genres:</span> {item.genres.join(', ')}
        </p>
      )}
      {item.description && <p className="description">{item.description}</p>}
      <button
        type="button"
        onClick={() => onLike(item)}
        className={liked ? 'liked' : ''}
        aria-pressed={liked}
      >
        {liked ? 'Liked' : 'Like'}
      </button>
    </article>
  );
}

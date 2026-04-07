import type { RecommendMode } from '../api/client';

const OPTIONS: { value: RecommendMode; label: string }[] = [
  { value: 'popular', label: 'Popular + Similar' },
  { value: 'hidden_gems', label: 'Less Popular + Similar' },
];

interface RecommendModeSelectorProps {
  value: RecommendMode;
  onChange: (mode: RecommendMode) => void;
  disabled?: boolean;
}

export function RecommendModeSelector({ value, onChange, disabled }: RecommendModeSelectorProps) {
  return (
    <div className="recommend-mode-selector">
      <label htmlFor="recommend-mode">How to rank suggestions</label>
      <select
        id="recommend-mode"
        value={value}
        onChange={(e) => onChange(e.target.value as RecommendMode)}
        disabled={disabled}
        aria-label="How to rank recommendations"
      >
        {OPTIONS.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      <p className="recommend-mode-hint">
        <strong>Popular + Similar</strong> boosts well-known titles that match your likes.{' '}
        <strong>Less Popular + Similar</strong> favors niche picks that still fit your taste.
      </p>
    </div>
  );
}

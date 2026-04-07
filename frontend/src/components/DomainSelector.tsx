import type { Domain, DomainInfo } from '../api/client';

interface DomainSelectorProps {
  domains: DomainInfo[];
  value: Domain;
  onChange: (domain: Domain) => void;
}

export function DomainSelector({ domains, value, onChange }: DomainSelectorProps) {
  return (
    <div className="domain-selector">
      <label htmlFor="domain">Domain</label>
      <select
        id="domain"
        value={value}
        onChange={(e) => onChange(e.target.value as Domain)}
        aria-label="Select domain"
      >
        {domains.map((d) => (
          <option key={d.id} value={d.id}>
            {d.label}
          </option>
        ))}
      </select>
    </div>
  );
}

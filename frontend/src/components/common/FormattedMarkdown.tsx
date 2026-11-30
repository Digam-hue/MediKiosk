import React from 'react';

interface FormattedMarkdownProps {
  text?: string | null;
  className?: string;
}

/**
 * Universal Formatted Markdown Component.
 * Strips raw markdown syntax (*, **, ###, -) and renders them as
 * beautiful, styled React components (bold, bullets, tables, badges, citations).
 */
export const FormattedMarkdown: React.FC<FormattedMarkdownProps> = ({ text, className = '' }) => {
  if (!text || typeof text !== 'string') return null;

  const lines = text.split('\n');
  const elements: React.ReactNode[] = [];
  let i = 0;

  // Inline formatter for bold, italic, citations 【...】, codes, links
  const renderInline = (raw: string, keyPrefix: string): React.ReactNode => {
    if (!raw) return null;
    const parts: React.ReactNode[] = [];
    let remaining = raw;
    let idx = 0;

    const push = (node: React.ReactNode) => {
      parts.push(<React.Fragment key={`${keyPrefix}-${idx++}`}>{node}</React.Fragment>);
    };

    // Regex matching:
    // 1. Citations: 【...】 or [...]
    // 2. Bold+Italic: ***...***
    // 3. Bold: **...**
    // 4. Italic: *...* or _..._
    // 5. Code: `...`
    // 6. Links: [text](url)
    const tokenRe = /(【([^】]+)】|\*\*\*([^*]+)\*\*\*|\*\*([^*]+)\*\*|\*([^*]+)\*|_([^_]+)_|`([^`]+)`|\[([^\]]+)\]\(([^)]+)\))/g;
    let last = 0;
    let m: RegExpExecArray | null;

    while ((m = tokenRe.exec(remaining)) !== null) {
      if (m.index > last) {
        // Plain text segment: remove any stray single asterisks
        const plain = remaining.slice(last, m.index).replace(/\*/g, '');
        if (plain) push(plain);
      }

      if (m[2]) {
        // 【VIS-000031 Prescription】 Citation badge
        push(
          <span className="inline-flex items-center px-2 py-0.5 mx-1 rounded-md bg-brand-primary/20 text-brand-sky border border-brand-primary/40 font-mono text-[11px] font-bold shadow-sm align-middle">
            📄 {m[2]}
          </span>
        );
      } else if (m[3]) {
        // ***bold+italic***
        push(<strong className="font-bold text-white italic">{m[3]}</strong>);
      } else if (m[4]) {
        // **bold**
        push(<strong className="font-bold text-white tracking-wide">{m[4]}</strong>);
      } else if (m[5]) {
        // *italic*
        push(<em className="italic text-slate-300">{m[5]}</em>);
      } else if (m[6]) {
        // _italic_
        push(<em className="italic text-slate-300">{m[6]}</em>);
      } else if (m[7]) {
        // `code`
        push(
          <code className="px-1.5 py-0.5 rounded bg-dark-700 font-mono text-xs text-brand-sky border border-slate-700">
            {m[7]}
          </code>
        );
      } else if (m[8] && m[9]) {
        // [text](url)
        push(
          <a
            href={m[9]}
            target="_blank"
            rel="noopener noreferrer"
            className="text-brand-sky underline underline-offset-2 hover:text-sky-300"
          >
            {m[8]}
          </a>
        );
      }

      last = m.index + m[0].length;
    }

    if (last < remaining.length) {
      const remainingPlain = remaining.slice(last).replace(/\*/g, '');
      if (remainingPlain) push(remainingPlain);
    }

    return parts;
  };

  while (i < lines.length) {
    const rawLine = lines[i];
    const trimmed = rawLine.trim();
    const key = `blk-${i}`;

    // 1. Blank line
    if (!trimmed) {
      i++;
      continue;
    }

    // 2. Horizontal separator
    if (/^[-*_]{3,}\s*$/.test(trimmed)) {
      elements.push(<hr key={key} className="border-slate-700/80 my-3" />);
      i++;
      continue;
    }

    // 3. Headings (#, ##, ###, ####)
    const hMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (hMatch) {
      const level = hMatch[1].length;
      const hText = hMatch[2];
      const cls =
        level === 1
          ? 'text-base font-extrabold text-white mt-3 mb-1.5 pb-1 border-b border-slate-700'
          : level === 2
          ? 'text-sm font-bold text-brand-sky mt-2.5 mb-1'
          : 'text-xs font-bold uppercase tracking-wider text-slate-300 mt-2 mb-0.5';

      elements.push(
        <div key={key} className={cls}>
          {renderInline(hText, `${key}-h`)}
        </div>
      );
      i++;
      continue;
    }

    // 4. Markdown Tables
    if (trimmed.startsWith('|') && trimmed.endsWith('|')) {
      const tableLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i]);
        i++;
      }

      const rows = tableLines
        .filter((l) => !/^\s*\|[-:\s|]+\|\s*$/.test(l)) // Filter out |---| separator rows
        .map((l) =>
          l
            .trim()
            .replace(/^\||\|$/g, '')
            .split('|')
            .map((c) => c.trim())
        );

      if (rows.length > 0) {
        const head = rows[0];
        const body = rows.slice(1);

        elements.push(
          <div key={key} className="overflow-x-auto my-3 rounded-xl border border-slate-700 bg-dark-800/60 shadow-inner">
            <table className="w-full text-xs">
              <thead>
                <tr className="bg-dark-700/90 border-b border-slate-700 text-brand-sky">
                  {head.map((cell, ci) => (
                    <th key={ci} className="px-3.5 py-2 text-left font-bold whitespace-nowrap">
                      {renderInline(cell, `${key}-th-${ci}`)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800">
                {body.map((row, ri) => (
                  <tr key={ri} className="hover:bg-dark-700/40 transition-colors">
                    {row.map((cell, ci) => (
                      <td key={ci} className="px-3.5 py-2 text-slate-200">
                        {renderInline(cell, `${key}-td-${ri}-${ci}`)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      }
      continue;
    }

    // 5. Unordered List Items (- item, * item, • item)
    if (/^[-*•]\s+/.test(trimmed)) {
      const listItems: string[] = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        listItems.push(lines[i].trim().replace(/^[-*•]\s+/, ''));
        i++;
      }

      elements.push(
        <ul key={key} className="space-y-1.5 my-2">
          {listItems.map((item, liIdx) => (
            <li key={liIdx} className="flex items-start gap-2.5 text-xs text-slate-200 leading-relaxed">
              <span className="w-1.5 h-1.5 rounded-full bg-brand-sky mt-1.5 shrink-0" />
              <div className="flex-1">{renderInline(item, `${key}-li-${liIdx}`)}</div>
            </li>
          ))}
        </ul>
      );
      continue;
    }

    // 6. Numbered List Items (1. item, 2. item)
    if (/^\d+\.\s+/.test(trimmed)) {
      const listItems: string[] = [];
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        listItems.push(lines[i].trim().replace(/^\d+\.\s+/, ''));
        i++;
      }

      elements.push(
        <ol key={key} className="space-y-1.5 my-2 list-decimal list-inside text-xs text-slate-200 leading-relaxed">
          {listItems.map((item, liIdx) => (
            <li key={liIdx} className="pl-1">
              <span>{renderInline(item, `${key}-oli-${liIdx}`)}</span>
            </li>
          ))}
        </ol>
      );
      continue;
    }

    // 7. Regular Paragraph
    elements.push(
      <p key={key} className="text-xs sm:text-sm text-slate-200 leading-relaxed my-1">
        {renderInline(trimmed, `${key}-p`)}
      </p>
    );
    i++;
  }

  return <div className={`space-y-1 ${className}`}>{elements}</div>;
};

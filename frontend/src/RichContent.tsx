import Markdown from 'react-markdown'
import gfm from 'remark-gfm'
import math from 'remark-math'
import katex from 'rehype-katex'
import highlight from 'rehype-highlight'
import 'katex/dist/katex.min.css'
import 'highlight.js/styles/github.css'
import './rich.css'

export default function RichContent({ text, sources = [] }: { text: string; sources?: string[] }) {
  return (
    <div className="rich">
      <Markdown
        skipHtml
        remarkPlugins={[gfm, math]}
        rehypePlugins={[
          [katex, { trust: false, strict: 'error', maxExpand: 250, maxSize: 10 }],
          [highlight, { detect: false }],
        ]}
        urlTransform={(url) => (/^https?:\/\//i.test(url) ? url : '')}
        components={{
          img: ({ alt }) => <span>{alt}</span>,
          a: ({ href, children }) =>
            href ? (
              <a href={href} rel="noreferrer noopener">
                {children}
              </a>
            ) : (
              <span>{children}</span>
            ),
        }}
      >
        {text}
      </Markdown>
      {sources.length > 0 && <small>Sources · {sources.join(' · ')}</small>}
    </div>
  )
}

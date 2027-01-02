import { render, screen } from '@testing-library/react'
import { it, expect } from 'vitest'
import RichContent from './RichContent'
it('renders Unicode, tables, lists, code, references and math', () => {
  const { container } = render(
    <RichContent
      sources={['Block 1']}
      text={
        '# 学校 · Trường học\n\n- item\n\n|a|b|\n|-|-|\n|1|2|\n\n`code` $x^2$\n\n$$\ny=1\n$$\n\n```js\nconst n = 2\n```'
      }
    />,
  )
  expect(screen.getByRole('heading')).toHaveTextContent('学校')
  for (const sel of ['table', 'li', 'pre .hljs-keyword', '.katex-display', 'p .katex', 'small'])
    expect(container.querySelector(sel)).toBeTruthy()
})
it('blocks active content and renders broken math safely', () => {
  const { container } = render(
    <RichContent
      text={
        '<script>alert(1)</script>\n\n[x](javascript:evil) ![a](https://invalid.test) $\\frac{1}{$ $\\href{javascript:evil}{x}$'
      }
    />,
  )
  expect(container.querySelector('script,a,img,iframe')).toBeNull()
  expect(container.querySelector('.katex-error')).toBeTruthy()
})

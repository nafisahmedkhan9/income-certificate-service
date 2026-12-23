import { useTranslation } from 'react-i18next'

export function Logo({ dark = false }: { dark?: boolean }) {
  const { t } = useTranslation()
  return (
    <span className="flex items-center gap-3">
      <img src="/favicon.svg" alt="" className="size-10 rounded-md ring-1 ring-white/30" />
      <span className="leading-tight">
        <span className="block text-lg font-bold">{t('app.name')}</span>
        <span className={`block text-sm ${dark ? 'text-brand-100' : 'text-muted'}`}>
          {t('app.tagline')}
        </span>
      </span>
    </span>
  )
}

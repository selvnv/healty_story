import { timezoneIds } from './timezoneIds'

interface TimezoneOption {
  value: string
  label: string
}

interface TimezoneGroup {
  label: string
  options: TimezoneOption[]
}

const cityNames: Record<string, string> = {
  UTC: 'Всемирное время',
  'Europe/Kaliningrad': 'Калининград',
  'Europe/Moscow': 'Москва',
  'Europe/Kirov': 'Киров',
  'Europe/Volgograd': 'Волгоград',
  'Europe/Astrakhan': 'Астрахань',
  'Europe/Saratov': 'Саратов',
  'Europe/Ulyanovsk': 'Ульяновск',
  'Europe/Samara': 'Самара',
  'Asia/Yekaterinburg': 'Екатеринбург',
  'Asia/Omsk': 'Омск',
  'Asia/Novosibirsk': 'Новосибирск',
  'Asia/Barnaul': 'Барнаул',
  'Asia/Tomsk': 'Томск',
  'Asia/Novokuznetsk': 'Новокузнецк',
  'Asia/Krasnoyarsk': 'Красноярск',
  'Asia/Irkutsk': 'Иркутск',
  'Asia/Chita': 'Чита',
  'Asia/Yakutsk': 'Якутск',
  'Asia/Khandyga': 'Хандыга',
  'Asia/Vladivostok': 'Владивосток',
  'Asia/Ust-Nera': 'Усть-Нера',
  'Asia/Magadan': 'Магадан',
  'Asia/Sakhalin': 'Сахалин',
  'Asia/Srednekolymsk': 'Среднеколымск',
  'Asia/Kamchatka': 'Камчатка',
  'Asia/Anadyr': 'Анадырь',
  'Europe/Helsinki': 'Хельсинки',
  'Europe/Minsk': 'Минск',
  'Europe/Kyiv': 'Киев',
  'Europe/Kiev': 'Киев',
  'Europe/Riga': 'Рига',
  'Europe/Tallinn': 'Таллин',
  'Europe/Vilnius': 'Вильнюс',
  'Europe/London': 'Лондон',
  'Europe/Paris': 'Париж',
  'Europe/Berlin': 'Берлин',
  'Europe/Istanbul': 'Стамбул',
  'Asia/Almaty': 'Алматы',
  'Asia/Tashkent': 'Ташкент',
  'Asia/Bishkek': 'Бишкек',
  'Asia/Tbilisi': 'Тбилиси',
  'Asia/Yerevan': 'Ереван',
  'Asia/Baku': 'Баку',
  'Asia/Dubai': 'Дубай',
  'Asia/Kolkata': 'Калькутта',
  'Asia/Calcutta': 'Калькутта',
  'Asia/Kathmandu': 'Катманду',
  'Asia/Shanghai': 'Шанхай',
  'Asia/Tokyo': 'Токио',
  'America/New_York': 'Нью-Йорк',
  'America/Los_Angeles': 'Лос-Анджелес',
}

function offsetMinutes(timezone: string, date: Date): number | null {
  try {
    const name = new Intl.DateTimeFormat('en-US', {
      timeZone: timezone,
      timeZoneName: 'longOffset',
    }).formatToParts(date).find(part => part.type === 'timeZoneName')?.value
    if (name === 'GMT') return 0
    const match = name?.match(/^GMT([+-])(\d{2}):(\d{2})$/)
    if (match) return (Number(match[2]) * 60 + Number(match[3])) * (match[1] === '-' ? -1 : 1)
  } catch {
    // Older browser timezone databases may not recognize every valid IANA zone.
  }
  return null
}

function formatOffset(minutes: number): string {
  const absolute = Math.abs(minutes)
  const hours = String(Math.floor(absolute / 60)).padStart(2, '0')
  const remainder = String(absolute % 60).padStart(2, '0')
  return `UTC${minutes < 0 ? '-' : '+'}${hours}:${remainder}`
}

export function groupTimezones(savedTimezone: string, deviceTimezone: string, date = new Date()): TimezoneGroup[] {
  // Always include the stored identifier, even when it is a legacy IANA alias.
  // The device zone appears once in its own group for quick selection.
  const values = new Set(['UTC', ...timezoneIds, savedTimezone, deviceTimezone])
  const grouped = new Map<number | null, TimezoneOption[]>()
  const deviceOptions: TimezoneOption[] = []

  for (const value of values) {
    if (!value) continue
    const offset = offsetMinutes(value, date)
    const city = cityNames[value] ?? value.replace(/_/g, ' ')
    const option = { value, label: offset === null ? city : `${city} (${formatOffset(offset)})` }
    if (value === deviceTimezone) {
      deviceOptions.push(option)
    } else {
      const group = grouped.get(offset) ?? []
      group.push(option)
      grouped.set(offset, group)
    }
  }

  return [
    ...(deviceOptions.length ? [{ label: 'Часовой пояс устройства', options: deviceOptions }] : []),
    ...[...grouped.entries()]
      .sort(([a], [b]) => (a ?? Infinity) - (b ?? Infinity))
      .map(([offset, options]) => ({
        label: offset === null ? 'Смещение недоступно' : formatOffset(offset),
        options: options.sort((a, b) => a.label.localeCompare(b.label, 'ru')),
      })),
  ]
}

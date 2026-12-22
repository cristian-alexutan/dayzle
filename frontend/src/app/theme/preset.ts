import { definePreset } from '@primeuix/themes'
import Aura from '@primeuix/themes/aura'

// The variables already change between light and dark mode (see styles/theme.css), so both of
// PrimeVue's color schemes point to the same ones. PrimeVue's "primary" is the app's ink: main
// buttons, focus rings and selected options are ink, like the selected tab in the header. The
// shapes PrimeVue's tokens can't express (solid shadows, outlines) are in styles/primevue.css.
const semanticColors = {
  primary: {
    color: 'var(--dz-ink)',
    contrastColor: 'var(--dz-on-ink)',
    hoverColor: 'var(--dz-ink-hover)',
    activeColor: 'var(--dz-ink-hover)',
  },
  highlight: {
    background: 'var(--dz-surface-soft)',
    focusBackground: 'var(--dz-surface-soft)',
    color: 'var(--dz-text)',
    focusColor: 'var(--dz-text)',
  },
  focusRing: {
    shadow: 'none',
  },
  formField: {
    background: 'var(--dz-surface)',
    disabledBackground: 'var(--dz-surface-soft)',
    filledBackground: 'var(--dz-surface)',
    filledHoverBackground: 'var(--dz-surface)',
    filledFocusBackground: 'var(--dz-surface)',
    borderColor: 'var(--dz-border)',
    hoverBorderColor: 'var(--dz-border-strong)',
    focusBorderColor: 'var(--dz-ink)',
    invalidBorderColor: 'var(--dz-accent-strong)',
    color: 'var(--dz-text)',
    disabledColor: 'var(--dz-text-muted)',
    placeholderColor: 'var(--dz-text-muted)',
    invalidPlaceholderColor: 'var(--dz-accent-strong)',
    floatLabelColor: 'var(--dz-text-muted)',
    floatLabelFocusColor: 'var(--dz-text)',
    floatLabelActiveColor: 'var(--dz-text-muted)',
    floatLabelInvalidColor: 'var(--dz-accent-strong)',
    iconColor: 'var(--dz-text-muted)',
    shadow: 'none',
  },
  content: {
    background: 'var(--dz-surface)',
    hoverBackground: 'var(--dz-surface-soft)',
    borderColor: 'var(--dz-border)',
    color: 'var(--dz-text)',
    hoverColor: 'var(--dz-text)',
  },
  text: {
    color: 'var(--dz-text)',
    hoverColor: 'var(--dz-text)',
    mutedColor: 'var(--dz-text-muted)',
    hoverMutedColor: 'var(--dz-text)',
  },
  overlay: {
    select: {
      background: 'var(--dz-surface)',
      borderColor: 'var(--dz-border)',
      color: 'var(--dz-text)',
    },
    popover: {
      background: 'var(--dz-surface)',
      borderColor: 'var(--dz-border)',
      color: 'var(--dz-text)',
    },
    modal: {
      background: 'var(--dz-surface)',
      borderColor: 'var(--dz-border)',
      color: 'var(--dz-text)',
    },
  },
  list: {
    option: {
      focusBackground: 'var(--dz-surface-soft)',
      selectedBackground: 'var(--dz-surface-soft)',
      selectedFocusBackground: 'var(--dz-surface-soft)',
      color: 'var(--dz-text)',
      focusColor: 'var(--dz-text)',
      selectedColor: 'var(--dz-text)',
      selectedFocusColor: 'var(--dz-text)',
    },
  },
  mask: {
    background: 'rgb(23 20 31 / 0.45)',
  },
}

// Secondary buttons are white stickers with an outline; text buttons are ink on nothing.
const buttonColors = {
  root: {
    secondary: {
      background: 'var(--dz-surface)',
      hoverBackground: 'var(--dz-surface-soft)',
      activeBackground: 'var(--dz-surface-soft)',
      borderColor: 'transparent',
      hoverBorderColor: 'transparent',
      activeBorderColor: 'transparent',
      color: 'var(--dz-text)',
      hoverColor: 'var(--dz-text)',
      activeColor: 'var(--dz-text)',
      focusRing: { color: 'var(--dz-link)', shadow: 'none' },
    },
    success: {
      background: 'var(--dz-primary)',
      hoverBackground: 'var(--dz-primary-hover)',
      activeBackground: 'var(--dz-primary-active)',
      borderColor: 'transparent',
      hoverBorderColor: 'transparent',
      activeBorderColor: 'transparent',
      color: 'var(--dz-on-primary)',
      hoverColor: 'var(--dz-on-primary)',
      activeColor: 'var(--dz-on-primary)',
      focusRing: { color: 'var(--dz-link)', shadow: 'none' },
    },
    danger: {
      background: 'var(--dz-accent)',
      hoverBackground: 'var(--dz-accent)',
      activeBackground: 'var(--dz-accent)',
      borderColor: 'transparent',
      hoverBorderColor: 'transparent',
      activeBorderColor: 'transparent',
      color: 'var(--dz-on-accent)',
      hoverColor: 'var(--dz-on-accent)',
      activeColor: 'var(--dz-on-accent)',
      focusRing: { color: 'var(--dz-link)', shadow: 'none' },
    },
  },
  outlined: {
    primary: {
      hoverBackground: 'var(--dz-surface-soft)',
      activeBackground: 'var(--dz-surface-soft)',
      borderColor: 'var(--dz-border)',
      color: 'var(--dz-text)',
    },
    secondary: {
      hoverBackground: 'var(--dz-surface-soft)',
      activeBackground: 'var(--dz-surface-soft)',
      borderColor: 'var(--dz-border)',
      color: 'var(--dz-text)',
    },
  },
  text: {
    primary: {
      hoverBackground: 'var(--dz-surface-soft)',
      activeBackground: 'var(--dz-surface-soft)',
      color: 'var(--dz-text)',
    },
    secondary: {
      hoverBackground: 'var(--dz-surface-soft)',
      activeBackground: 'var(--dz-surface-soft)',
      color: 'var(--dz-text-muted)',
    },
  },
  link: {
    color: 'var(--dz-link)',
    hoverColor: 'var(--dz-link)',
    activeColor: 'var(--dz-link)',
  },
}

const messageColors = {
  error: {
    background: 'transparent',
    borderColor: 'transparent',
    color: 'var(--dz-accent-strong)',
    shadow: 'none',
  },
  success: {
    background: 'transparent',
    borderColor: 'transparent',
    color: 'var(--dz-primary-strong)',
    shadow: 'none',
  },
  // Notices such as "you have every letter" or "no puzzle today": muted ink, never Aura's blue.
  info: {
    background: 'transparent',
    borderColor: 'transparent',
    color: 'var(--dz-text-muted)',
    shadow: 'none',
  },
}

/** PrimeVue's Aura theme using the app's colors, which are defined in styles/theme.css. */
export const DayzlePreset = definePreset(Aura, {
  semantic: {
    // Ink and lilac shades, used where Aura asks for a numbered primary shade.
    primary: {
      50: '#f4f1fd',
      100: '#e6e1f5',
      200: '#cfcadb',
      300: '#b5afc4',
      400: '#8e86a6',
      500: '#6f6884',
      600: '#5e5675',
      700: '#463e5e',
      800: '#3a3254',
      900: '#2a2340',
      950: '#1c1830',
    },
    borderRadius: {
      xs: '6px',
      sm: '10px',
      md: '16px',
      lg: '22px',
      xl: '28px',
    },
    focusRing: {
      width: '3px',
      style: 'solid',
      color: 'var(--dz-link)',
      offset: '2px',
    },
    formField: {
      paddingX: '1rem',
      paddingY: '0.75rem',
      borderRadius: '16px',
      focusRing: {
        width: '0',
        style: 'none',
        color: 'transparent',
        offset: '0',
        shadow: 'none',
      },
    },
    colorScheme: {
      light: {
        ...semanticColors,
        surface: {
          0: '#ffffff',
          50: '#f9f8fd',
          100: '#f4f1fd',
          200: '#e6e1f5',
          300: '#cfcadb',
          400: '#b5afc4',
          500: '#8e86a6',
          600: '#5e5675',
          700: '#463e5e',
          800: '#3a3254',
          900: '#2a2340',
          950: '#1c1830',
        },
      },
      dark: {
        ...semanticColors,
        surface: {
          0: '#ffffff',
          50: '#f3f0fa',
          100: '#ddd7ec',
          200: '#b4adc7',
          300: '#8e86a6',
          400: '#6f6884',
          500: '#4a4458',
          600: '#3a3449',
          700: '#332d42',
          800: '#2c2739',
          900: '#221e2e',
          950: '#17141f',
        },
      },
    },
  },
  components: {
    button: {
      root: {
        borderRadius: '16px',
        roundedBorderRadius: '999px',
        paddingX: '1.25rem',
        paddingY: '0.75rem',
        label: { fontWeight: '600' },
      },
      colorScheme: { light: buttonColors, dark: buttonColors },
    },
    card: {
      root: {
        borderRadius: '28px',
        shadow: 'var(--dz-shadow-card)',
      },
      body: { padding: '1.5rem' },
      title: { fontSize: '1.375rem', fontWeight: '700' },
    },
    dialog: {
      root: {
        borderRadius: '28px',
        shadow: 'var(--dz-shadow-card), var(--dz-shadow-lift)',
      },
      title: { fontSize: '1.5rem', fontWeight: '700' },
    },
    message: {
      colorScheme: { light: messageColors, dark: messageColors },
    },
  },
})

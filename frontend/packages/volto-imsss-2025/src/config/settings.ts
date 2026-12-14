import type { ConfigType } from '@plone/registry';
import FooterLogin from '../components/FooterLogin/FooterLogin';
import FooterContact from '../components/FooterContact/FooterContact';
import EventView from '../components/EventView/EventView';
import EventSummary from '../components/EventSummary/EventSummary';
import ExpiryBanner from '@plone-collective/volto-account-expiry/components/ExpiryBanner';
import { contactFormToken } from '../components/ContactForm/contactForm';
import UserGuide from '../components/UserGuide/UserGuide';

export default function install(config: ConfigType) {
  // Language settings
  config.settings.isMultilingual = false;
  config.settings.supportedLanguages = ['en'];
  config.settings.defaultLanguage = 'en';

  // Plone's time zone (Site Setup > Date and Time). Plone stores a whole-day
  // event as midnight to 23:59:59 in this zone; the event view needs it to
  // show the right day to visitors elsewhere.
  config.settings.siteTimeZone = 'America/Chicago';

  // collective.accountexpiry counts the days to an account's expiry in the
  // same time zone.
  config.settings.accountExpiry = {
    ...config.settings.accountExpiry,
    timeZone: config.settings.siteTimeZone,
  };

  // The IMSSS colours in the block colour picker (a block's style settings),
  // after VLT's Default and Grey. "high-contrast" is the colour of cards in a
  // grid block with that background. VLT gives the grid block its own copy
  // of the list, so update that too.
  config.blocks.themes = [
    ...(config.blocks.themes ?? []),
    {
      style: {
        '--theme-color': '#762b29',
        '--theme-high-contrast-color': '#f2efec',
        '--theme-foreground-color': '#fff',
        '--theme-low-contrast-foreground-color': '#f2efec',
      },
      name: 'burgundy',
      label: 'Burgundy',
    },
    {
      style: {
        '--theme-color': '#f2efec',
        '--theme-high-contrast-color': '#fff',
        '--theme-foreground-color': '#762b29',
        '--theme-low-contrast-foreground-color': '#5f211f',
      },
      name: 'parchment',
      label: 'Parchment',
    },
  ];
  if (config.blocks.blocksConfig.gridBlock) {
    config.blocks.blocksConfig.gridBlock.themes = config.blocks.themes;
  }

  // Event pages: VLT's view, but whole-day events show the date only.
  // VLT registers its own EventView; this add-on loads after VLT.
  config.views.contentTypesViews.Event = EventView;

  // Event dates in listings and teasers, in the site's time zone. Replaces
  // VLT's Summary component for Event.
  config.registerComponent({
    name: 'Summary',
    component: EventSummary,
    dependencies: ['Event'],
  });

  // Move the Log in link from the header's top row to the end of the footer.
  // VLT registers Anontools in the headerTools slot; this add-on loads after
  // VLT, so the registration is there to remove.
  config.unRegisterSlotComponent('headerTools', 'Anontools', 0);
  config.registerSlotComponent({
    slot: 'postFooter',
    name: 'FooterLogin',
    component: FooterLogin,
  });

  // A "Contact us" link at the top of the footer on every page.
  config.registerSlotComponent({
    slot: 'footer',
    name: 'FooterContact',
    component: FooterContact,
  });

  // The contact form's spam-check token (customized ContactForm).
  config.addonReducers = { ...config.addonReducers, contactFormToken };

  // collective.accountexpiry's warning banner, for a logged-in user whose
  // account expires soon: moved from above the content to the very top of
  // every page, like the user guide banner. The add-on loads first.
  config.unRegisterSlotComponent('aboveContent', 'AccountExpiryBanner', 0);
  config.registerSlotComponent({
    slot: 'aboveHeader',
    name: 'AccountExpiryBanner',
    component: ExpiryBanner,
  });

  // The Plone user guide: a link in the personal tools menu, and a banner
  // the first time someone is logged in. After the expiry banner, so that
  // one comes first.
  config.registerSlotComponent({
    slot: 'aboveHeader',
    name: 'UserGuide',
    component: UserGuide,
  });

  return config;
}

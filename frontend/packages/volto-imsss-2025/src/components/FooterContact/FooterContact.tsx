import UniversalLink from '@plone/volto/components/manage/UniversalLink/UniversalLink';

/**
 * A "Contact us" link to the contact form, at the top of the footer on
 * every page. VLT's own footer links need its site behaviors, which
 * new.imsss.net doesn't have.
 */
const FooterContact = () => (
  <div className="footer-contact">
    <UniversalLink href="/contact-form">Contact us</UniversalLink>
  </div>
);

export default FooterContact;

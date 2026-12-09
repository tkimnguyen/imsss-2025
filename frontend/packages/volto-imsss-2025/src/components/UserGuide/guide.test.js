import { markClosed, storageKey, wasClosed } from './guide';

const memoryStorage = () => {
  const data = {};
  return {
    getItem: (key) => (key in data ? data[key] : null),
    setItem: (key, value) => {
      data[key] = String(value);
    },
  };
};

describe('the user guide banner', () => {
  it('shows until the user closes it', () => {
    const storage = memoryStorage();
    expect(wasClosed('eliza', storage)).toBe(false);
    markClosed('eliza', storage);
    expect(wasClosed('eliza', storage)).toBe(true);
  });

  it('is remembered for each user separately', () => {
    const storage = memoryStorage();
    markClosed('eliza', storage);
    expect(wasClosed('kim', storage)).toBe(false);
    expect(storageKey('kim')).not.toBe(storageKey('eliza'));
  });

  it('still shows when the browser blocks storage', () => {
    const blocked = {
      getItem: () => {
        throw new Error('blocked');
      },
      setItem: () => {
        throw new Error('blocked');
      },
    };
    expect(() => markClosed('eliza', blocked)).not.toThrow();
    expect(wasClosed('eliza', blocked)).toBe(false);
  });
});

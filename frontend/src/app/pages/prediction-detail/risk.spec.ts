import { barWidth, compass, riskBand } from './risk';

describe('risk helpers', () => {
  it('maps probabilities to bands', () => {
    expect(riskBand(0.1)).toBe('low');
    expect(riskBand(0.4)).toBe('moderate');
    expect(riskBand(0.69)).toBe('moderate');
    expect(riskBand(0.7)).toBe('high');
  });

  it('scales contribution bars to the largest absolute delta', () => {
    expect(barWidth(-0.05, 0.1)).toBe(50);
    expect(barWidth(0.1, 0.1)).toBe(100);
    expect(barWidth(0.1, 0)).toBe(0);
  });

  it('converts the direction the wind blows from into a compass label', () => {
    expect(compass(0)).toBe('N');
    expect(compass(360)).toBe('N');
    expect(compass(240)).toBe('SW');
    expect(compass(90)).toBe('E');
    expect(compass(null)).toBe('—');
  });
});

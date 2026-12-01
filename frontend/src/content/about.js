/**
 * The "About" section at the bottom of the landing page (navbar → About).
 *
 * To change it, edit this file and redeploy:
 *   - photo: replace src/assets/about/photo.jpg with a new image (same file name). It's shown
 *     in a 4:5 frame with soft corners, so a head-and-shoulders portrait about 900×1100 px or
 *     larger looks sharpest. (photo-original.jpg is the uncropped source of the current photo.)
 *   - photoFocus / photoZoom: which point of the photo to centre on (x% y%) and how far to
 *     zoom in. Keep photoZoom at 1 for a cropped portrait — zooming in the browser stretches
 *     the pixels and makes the photo look soft.
 *   - links: e.g. [{ label: 'LinkedIn', href: 'https://www.linkedin.com/in/…' }]; empty shows none.
 */
import photo from '@/assets/about/photo.jpg'

export const about = {
  heading: 'The person behind KAFKA',
  bio: "I'm Akshith Shetty, a final-year AI & ML student. KAFKA is my effort to make interview preparation simpler, more focused and less stressful, so that you're ready for your next interview.",
  photo,
  photoAlt: 'Akshith Shetty',
  photoFocus: '50% 50%',
  photoZoom: 1,
  links: [],
}

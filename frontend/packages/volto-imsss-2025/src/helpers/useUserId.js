import { useSelector } from 'react-redux';
import jwtDecode from 'jwt-decode';

/** The logged-in user's id, from their Volto token, or null. */
const useUserId = () => {
  const token = useSelector((state) => state.userSession?.token);
  if (!token) return null;
  try {
    return jwtDecode(token).sub || null;
  } catch {
    return null;
  }
};

export default useUserId;

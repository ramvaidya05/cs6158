
import org.apache.commons.validator.routines.checkdigit.*;
import java.io.*;
public class Luhn17Oracle {
    public static void main(String[] args) throws Exception {
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "UTF-8"));
        String line;
        while ((line = in.readLine()) != null) {
            String[] p = line.split("\t", -1);
            String data = null;
            if (!p[1].equals("-")) {
                StringBuilder b = new StringBuilder();
                for (int i = 0; i < p[1].length(); i += 4) b.append((char) Integer.parseInt(p[1].substring(i, i + 4), 16));
                data = b.toString();
            }
            try {
                if (p[0].equals("isValid")) {
                    System.out.println("ok\tB" + LuhnCheckDigit.LUHN_CHECK_DIGIT.isValid(data));
                } else {
                    String r = LuhnCheckDigit.LUHN_CHECK_DIGIT.calculate(data);
                    StringBuilder h = new StringBuilder();
                    for (char c : r.toCharArray()) h.append(String.format("%04x", (int) c));
                    System.out.println("ok\tS" + h);
                }
            } catch (Exception e) {
                System.out.println("exception\t" + e.getClass().getSimpleName());
            }
        }
    }
}

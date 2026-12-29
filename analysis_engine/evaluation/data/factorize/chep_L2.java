import java.util.Scanner;

/** Phan tich mot so ra thua so nguyen to */
public class Main
{
    static void factor(int number)
    {
        // thu tung uoc
        for (int d = 2; d * d <= number; d++)
        {
            while (number % d == 0)
            {
                System.out.print(d + " ");
                number = number / d;
            }
        }
        if (number > 1)
        {
            System.out.print(number);
        }
    }

    public static void main(String[] args)
    {
        Scanner input = new Scanner(System.in);
        int number = input.nextInt();
        factor(number);
    }
}

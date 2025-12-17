from datetime import (
    datetime,
    timedelta,
)  # For time tracking and time manipulation
from matplotlib import pyplot as plt  # For creating plots and visualizations
from matplotlib.widgets import (
    Slider,
)  # For interactive controls in the visualization


def round_to_half(number: float) -> float:
    """
    Rounds a number to the nearest 0.5.

    Args:
        number (float): The number to round

    Returns:
        float: The rounded number (to nearest 0.5)

    Example:
        round_to_half(2.3) returns 2.5
        round_to_half(2.1) returns 2.0
    """
    return round(number * 2) / 2


class PIDController:
    """
    PID Controller with Back-Calculation Anti-Windup.

    This class implements a Proportional-Integral-Derivative controller
    with anti-windup protection using the back-calculation method.
    PID controllers are used for process control applications to maintain
    a process variable at a desired setpoint.
    """

    def __init__(
        self,
        Kp: float,  # Proportional gain
        Ki: float,  # Integral gain
        Kd: float,  # Derivative gain
        target: float,  # Setpoint value
        Kb: float = 0.1,  # Back-calculation gain for anti-windup
        max_rate: float = 20.0,  # Maximum output value
    ) -> None:
        """
        Initialize the PID controller with gains and parameters.

        Args:
            Kp: Proportional gain - affects response based on current error
            Ki: Integral gain - affects response based on accumulated error
            Kd: Derivative gain - affects response based on rate of error change
            target: The setpoint value the controller tries to achieve
            Kb: Back-calculation coefficient for anti-windup (default: 0.1)
            max_rate: Maximum allowed output value (default: 20.0)
        """
        self.Kp = Kp
        self.Ki = Ki
        self.Kd = Kd
        self.Kb = Kb
        self.target = target
        self.max_rate = max_rate
        self.error_sum = 0.0  # Accumulator for integral term
        self.last_error = 0.0  # Previous error for derivative term
        self.last_time = datetime.now()  # Timestamp for calculating time delta
        self.last_output = 0.0  # Last calculated output value

    def compute(self, current_value: float) -> float:
        """
        Calculate PID output value based on current process value.

        Args:
            current_value: Current measured value of the process variable

        Returns:
            float: Controller output value (rounded to nearest 0.5)

        Note:
            This method implements the PID algorithm with anti-windup protection.
            It calculates the time delta since last call automatically.
        """
        # Calculate time delta in minutes since last calculation
        dt_min = (datetime.now() - self.last_time).total_seconds() / 60.0
        self.last_time = datetime.now()

        # Calculate error (difference between target and current value)
        error = self.target - current_value

        # Update integral term (accumulated error × time) only if the deviation between
        # target and actual value is below the target value itself
        if abs(current_value - self.target) < self.target:
            self.error_sum += error * dt_min

        # Calculate derivative term (rate of change of error)
        derivative = (error - self.last_error) / dt_min if dt_min > 0 else 0.0
        self.last_error = error

        # Calculate raw output using PID formula
        raw_output = (
            self.Kp * error + self.Ki * self.error_sum + self.Kd * derivative
        )

        # Apply limits to output (saturation)
        output = max(0, min(self.max_rate, raw_output))

        # Anti-windup correction using back-calculation
        anti_windup_correction = self.Kb * (output - raw_output)
        self.error_sum += anti_windup_correction

        self.last_output = output

        # Return output rounded to nearest 0.5
        return round_to_half(output)


# Simulation function with fixed time steps
def simulate_pid(
    kp: float,  # Proportional gain
    ki: float,  # Integral gain
    kd: float,  # Derivative gain
    target: float,  # Target concentration in g/L
    max_rate: float,  # Maximum pump rate in %
    consumption_rate: float,  # Rate of glucose consumption in g/L/h
    max_feed_rate: float,  # Maximum feed rate in L/h at 100% pump speed
):
    """
    Simulate a fed-batch bioprocess with PID control of glucose concentration.

    Args:
        kp: Proportional gain for PID controller
        ki: Integral gain for PID controller
        kd: Derivative gain for PID controller
        target: Target glucose concentration (g/L)
        max_rate: Maximum allowed pump rate (%)
        consumption_rate: Rate at which glucose is consumed (g/L/h)
        max_feed_rate: Maximum feed rate in L/h at 100% pump speed

    Returns:
        tuple: (time_points, feed_rates, concentrations) - Lists containing simulation data

    This function simulates a bioprocess where:
    - Glucose is consumed at a constant rate
    - A PID controller adjusts a feed pump to maintain glucose concentration
    - Feed contains glucose at 500 g/L concentration
    """
    # Initialize PID controller with specified parameters
    pid = PIDController(kp, ki, kd, target, max_rate=max_rate)
    initial_concentration = 40.0  # g/L - Starting glucose concentration
    glucose_feed_concentration = (
        500.0  # g/L in feed - Concentration of glucose in feed solution
    )

    # Time points for simulation (0 to 600 minutes)
    time_points = list(range(0, 600))
    feed_rates = []  # List to store pump rates (%)
    concentrations = [
        initial_concentration
    ]  # List to store glucose concentrations

    current_concentration = initial_concentration
    # Set initial time for PID
    pid.last_time = datetime.now()
    for t in time_points[:-1]:
        # Simulate 1-minute step by adjusting last_time
        pid.last_time -= timedelta(minutes=1)
        feed_rate_percent = pid.compute(current_concentration)
        feed_rates.append(feed_rate_percent)
        # Feed rate in L/min: (percent / 100) * max_feed_rate (L/h) / 60
        feed_rate_l_min = (feed_rate_percent / 100.0) * max_feed_rate / 60.0
        # Glucose added in g/L/min: feed rate (L/min) * glucose conc (g/L)
        glucose_added = feed_rate_l_min * glucose_feed_concentration
        # Consumption rate in g/L/min: consumption_rate (g/L/h) / 60
        glucose_consumed = consumption_rate / 60.0
        # Update concentration (g/L)
        current_concentration += glucose_added - glucose_consumed
        concentrations.append(current_concentration)

    feed_rates.append(pid.last_output)  # Final feed rate
    return time_points, feed_rates, concentrations


def main():
    # Initial parameters
    init_kp = 2.0
    init_ki = 1.0
    init_kd = 1.0
    init_target = 40.0  # g/L
    init_max_rate = 20.0  # % (0-100)
    init_consumption_rate = 0.1  # g/L/h
    init_max_feed_rate = 0.1  # L/h (initial maximum feed rate)

    # Create figure and axes
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
    plt.subplots_adjust(bottom=0.28)  # Increased bottom margin for new slider

    # Initial plot
    time_points, feed_rates, concentrations = simulate_pid(
        init_kp,
        init_ki,
        init_kd,
        init_target,
        init_max_rate,
        init_consumption_rate,
        init_max_feed_rate,
    )
    (line1,) = ax1.plot(time_points, feed_rates, "b-", label="Feed Rate (%)")
    ax1.set_title("Feed Rate vs. Time for 500 g/L Glucose Feed")
    ax1.set_xlabel("Time (min)")
    ax1.set_ylabel("Feed Rate (%)")
    ax1.grid(True)
    ax1.legend()

    (line2,) = ax2.plot(
        time_points, concentrations, "g-", label="Concentration (g/L)"
    )
    global target_line
    target_line = ax2.axhline(
        y=init_target, color="r", linestyle="--", label="Target Concentration"
    )
    ax2.set_title("Concentration vs. Time")
    ax2.set_xlabel("Time (min)")
    ax2.set_ylabel("Concentration (g/L)")
    ax2.grid(True)
    ax2.legend()

    # Create sliders
    ax_target = plt.axes([0.15, 0.19, 0.65, 0.03])
    ax_kp = plt.axes([0.15, 0.16, 0.65, 0.03])
    ax_ki = plt.axes([0.15, 0.13, 0.65, 0.03])
    ax_kd = plt.axes([0.15, 0.10, 0.65, 0.03])
    ax_max_rate = plt.axes([0.15, 0.07, 0.65, 0.03])
    ax_consumption_rate = plt.axes([0.15, 0.04, 0.65, 0.03])
    ax_max_feed_rate = plt.axes([0.15, 0.01, 0.65, 0.03])

    slider_kp = Slider(ax_kp, "Kp", 0.0, 50.0, valinit=init_kp)
    slider_ki = Slider(ax_ki, "Ki", 0.0, 50.0, valinit=init_ki)
    slider_kd = Slider(ax_kd, "Kd", 0.0, 50.0, valinit=init_kd)
    slider_target = Slider(
        ax_target, "Target [g/L]", 20.0, 60.0, valinit=init_target
    )
    slider_max_rate = Slider(
        ax_max_rate, "Max Pump Rate [%]", 0.0, 100.0, valinit=init_max_rate
    )
    slider_consumption_rate = Slider(
        ax_consumption_rate,
        "Consumption rate [g/L/h]",
        0.0,
        10.0,
        valinit=init_consumption_rate,
    )
    slider_max_feed_rate = Slider(
        ax_max_feed_rate,
        "Pump Feed Rate at 100 % [L/h]",
        0.0,
        1.0,
        valinit=init_max_feed_rate,
    )  # New slider

    # Update function for sliders
    def update(val):
        kp = slider_kp.val
        ki = slider_ki.val
        kd = slider_kd.val
        target = slider_target.val
        max_rate = slider_max_rate.val
        consumption_rate = slider_consumption_rate.val
        max_feed_rate = slider_max_feed_rate.val  # Retrieve new slider value

        time_points, feed_rates, concentrations = simulate_pid(
            kp, ki, kd, target, max_rate, consumption_rate, max_feed_rate
        )

        line1.set_ydata(feed_rates)
        line2.set_ydata(concentrations)
        ax2.axhline
        global target_line
        target_line.remove()
        target_line = ax2.axhline(
            y=target, color="r", linestyle="--"
        )  # Update target line

        ax1.relim()
        ax1.autoscale_view()
        ax2.relim()
        ax2.autoscale_view()
        fig.canvas.draw_idle()

    # Connect sliders to update function
    slider_kp.on_changed(update)
    slider_ki.on_changed(update)
    slider_kd.on_changed(update)
    slider_target.on_changed(update)
    slider_max_rate.on_changed(update)
    slider_consumption_rate.on_changed(update)
    slider_max_feed_rate.on_changed(update)  # Connect new slider

    plt.show()


if __name__ == "__main__":
    main()

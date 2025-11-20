-- Drop function if it exists
DROP FUNCTION IF EXISTS GetTeamOfMentor;

-- Create GetTeamOfMentor function
DELIMITER $$

CREATE FUNCTION GetTeamOfMentor(mentor_player_id INT) 
RETURNS VARCHAR(100)
DETERMINISTIC
BEGIN
    DECLARE team_name_var VARCHAR(100);
    
    SELECT t.name INTO team_name_var
    FROM player p
    JOIN team t ON p.team_id = t.team_id
    WHERE p.player_id = mentor_player_id;
    
    RETURN team_name_var;
END$$

DELIMITER ;
